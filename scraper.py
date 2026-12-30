import argparse
import re
import time
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "PortfolioSampleBot/1.0 (public demo)"}
RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def save_csv(df: pd.DataFrame, out_path: str) -> None:
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8-sig")


def scrape_hn_api(out_path: str) -> None:
    url = "https://hn.algolia.com/api/v1/search?tags=front_page"
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    hits = resp.json().get("hits", [])

    rows = []
    for item in hits:
        obj_id = str(item.get("objectID", "")).strip()
        fallback_url = f"https://news.ycombinator.com/item?id={obj_id}" if obj_id else ""
        rows.append(
            {
                "id": obj_id,
                "title": (item.get("title") or "").strip(),
                "url": (item.get("url") or fallback_url).strip(),
                "author": (item.get("author") or "").strip(),
                "points": item.get("points") or 0,
                "num_comments": item.get("num_comments") or 0,
                "created_at": item.get("created_at") or "",
            }
        )

    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.drop_duplicates(subset=["id", "url"])
    save_csv(df, out_path)
    print(f"[API] Saved {len(df)} unique front-page stories to {out_path}")


def scrape_books_html(out_path: str, max_pages: int) -> None:
    if max_pages < 1:
        raise ValueError("--pages must be at least 1")

    page_url = "https://books.toscrape.com/"
    rows = []
    pages_scraped = 0

    for page_num in range(1, max_pages + 1):
        resp = requests.get(page_url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        resp.encoding = "utf-8"
        soup = BeautifulSoup(resp.text, "html.parser")
        pages_scraped += 1

        for card in soup.select("article.product_pod"):
            if not card.h3 or not card.h3.a:
                continue
            link = card.h3.a
            price_el = card.select_one("p.price_color")
            avail_el = card.select_one("p.instock.availability")
            rating_el = card.select_one("p.star-rating")

            price_raw = price_el.get_text(strip=True) if price_el else ""
            price_clean = re.sub(r"[^\d.]", "", price_raw)
            price_num = float(price_clean) if price_clean else None
            rating_classes = rating_el.get("class", []) if rating_el else []
            rating_word = rating_classes[1] if len(rating_classes) > 1 else ""

            rows.append(
                {
                    "title": link.get("title", "").strip(),
                    "price_gbp": price_num,
                    "rating": RATING_MAP.get(rating_word),
                    "availability": avail_el.get_text(strip=True) if avail_el else "",
                    "product_url": urljoin(page_url, link.get("href", "")),
                    "source_page": page_num,
                }
            )

        next_link = soup.select_one("li.next a")
        if not next_link or page_num == max_pages:
            break
        page_url = urljoin(page_url, next_link["href"])
        time.sleep(0.5)

    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.drop_duplicates(subset=["product_url"])
    save_csv(df, out_path)
    print(f"[HTML] Saved {len(df)} unique books across {pages_scraped} page(s) to {out_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Public API and HTML directory scraper")
    parser.add_argument("--mode", choices=["api", "html"], required=True)
    parser.add_argument("--pages", type=int, default=2, help="Pages to fetch for html mode")
    parser.add_argument("--out", default="output/scraped_data.csv")
    args = parser.parse_args()

    if args.mode == "api":
        scrape_hn_api(args.out)
    else:
        scrape_books_html(args.out, args.pages)
