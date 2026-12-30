import argparse
import re
from pathlib import Path

import pandas as pd

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def normalize_col(col: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(col).strip().lower()).strip("_")


def clean_phone(value: str) -> str:
    raw = str(value).strip()
    if not raw:
        return ""
    has_plus = raw.startswith("+")
    digits = re.sub(r"\D", "", raw)
    if len(digits) < 7:
        return ""
    return f"+{digits}" if has_plus else digits


def smart_title(value: str) -> str:
    text = str(value).strip()
    if not text:
        return ""
    return text.title() if (text.isupper() or text.islower()) else text


def create_demo_file(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    demo = pd.DataFrame(
        [
            {"Full Name ": "  RAHUL VERMA ", "Email Address": "Rahul.Verma@Example.com ", "Phone": "+91 98765-43210", "Company": "hyd homes"},
            {"Full Name ": "Rahul Verma", "Email Address": "rahul.verma@example.com", "Phone": "", "Company": ""},
            {"Full Name ": "priya nair", "Email Address": "priya@agency.in", "Phone": "99887 76655", "Company": "PixelCo"},
            {"Full Name ": "Bad Email Lead", "Email Address": "not-an-email", "Phone": "9123456789", "Company": "TestCo"},
            {"Full Name ": "Missing Email", "Email Address": "", "Phone": "123", "Company": "NoMail LLP"},
            {"Full Name ": "priya nair", "Email Address": "priya@agency.in", "Phone": "9988776655", "Company": "PixelCo"},
        ]
    )
    demo.to_csv(path, index=False, encoding="utf-8-sig")


def clean_leads(input_path: str, out_dir: str) -> None:
    in_path = Path(input_path)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    if in_path.suffix.lower() in {".xlsx", ".xls"}:
        df = pd.read_excel(in_path, dtype=str, keep_default_na=False)
    else:
        df = pd.read_csv(in_path, dtype=str, keep_default_na=False)

    total_in = len(df)
    df.columns = [normalize_col(c) for c in df.columns]
    for col in df.columns:
        df[col] = df[col].astype(str).str.strip()

    df = df.drop_duplicates()
    exact_dupes_removed = total_in - len(df)

    email_col = next((c for c in df.columns if "email" in c), None)
    name_col = next((c for c in df.columns if "name" in c), None)
    company_col = next((c for c in df.columns if "company" in c or "org" in c), None)
    phone_col = next((c for c in df.columns if "phone" in c or "mobile" in c), None)

    if name_col:
        df[name_col] = df[name_col].apply(smart_title)
    if company_col:
        df[company_col] = df[company_col].apply(smart_title)
    if phone_col:
        df[phone_col] = df[phone_col].apply(clean_phone)

    if email_col:
        df[email_col] = df[email_col].str.lower().str.strip()
        is_valid = df[email_col].apply(lambda x: bool(EMAIL_RE.match(x)))

        rejected = df[~is_valid].copy()
        rejected["reason"] = (rejected[email_col] == "").map(
            {True: "missing_email", False: "invalid_email_format"}
        )

        valid = df[is_valid].copy()
        if not valid.empty:
            valid["_filled_fields"] = valid.apply(
                lambda row: sum(str(v).strip() != "" for v in row), axis=1
            )
            valid = valid.sort_values(by="_filled_fields", ascending=False)
            before_dedupe = len(valid)
            valid = valid.drop_duplicates(subset=[email_col], keep="first").drop(
                columns=["_filled_fields"]
            )
            email_dupes_merged = before_dedupe - len(valid)
        else:
            email_dupes_merged = 0
    else:
        valid = df.copy()
        rejected = pd.DataFrame()
        email_dupes_merged = 0

    clean_file = out / "clean_leads.csv"
    rejected_file = out / "rejected_rows.csv"
    valid.to_csv(clean_file, index=False, encoding="utf-8-sig")
    rejected.to_csv(rejected_file, index=False, encoding="utf-8-sig")

    print(
        f"Input rows: {total_in}\n"
        f"Exact duplicates removed: {exact_dupes_removed}\n"
        f"Invalid/missing emails separated: {len(rejected)}\n"
        f"Duplicate emails merged (kept richest row): {email_dupes_merged}\n"
        f"Final clean rows: {len(valid)}\n"
        f"Saved -> {clean_file} and {rejected_file}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean and deduplicate messy CSV/Excel lead lists")
    parser.add_argument("--input", help="Path to messy .csv or .xlsx file")
    parser.add_argument("--demo", action="store_true", help="Generate and clean a messy sample CSV")
    parser.add_argument("--out", default="output")
    args = parser.parse_args()

    if args.demo:
        demo_path = Path(args.out) / "messy_sample_leads.csv"
        create_demo_file(demo_path)
        clean_leads(str(demo_path), args.out)
    elif args.input:
        clean_leads(args.input, args.out)
    else:
        parser.error("Provide --input <file> or --demo")
