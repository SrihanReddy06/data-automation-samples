# Quick Scraping & Workflow Automation Samples

A lightweight, portfolio-ready collection of Python data scripts and an n8n workflow template for common lead-capture, web scraping, and spreadsheet cleanup automations.

> **Data Sources Note:** All examples use public sandbox/API endpoints ([Hacker News Algolia API](https://hn.algolia.com/api) and [Books to Scrape](https://books.toscrape.com/)) and synthetic demo lead records. No private data or credentials are included.

---

## What's Included

| File | Purpose |
| :--- | :--- |
| `scraper.py` | CLI scraper with two modes: JSON API extraction (`--mode api` against Hacker News front page) and paginated HTML scraping (`--mode html` against Books to Scrape), with deduplication and UTF-8 CSV export. |
| `csv_cleaner.py` | Cleans and deduplicates messy `.csv` or `.xlsx` lead lists (`dtype=str, keep_default_na=False` to preserve phone numbers and IDs), normalizes headers/names/companies/phones, validates emails, keeps the richest record per duplicate email, and splits invalid rows into a separate rejection log. |
| `lead_webhook_to_sheet.json` | Credential-free n8n workflow (`Webhook` → `Clean & Validate Lead` Code node → `Valid Email?` IF branch → `Append to Google Sheets` or `Log Invalid Lead`). |
| `output/` | Verified sample CSV outputs generated from the commands below (tracked in Git so reviewers can inspect spreadsheets directly on GitHub). |

---

## Sample Outputs

Each file in `output/` was generated and verified using the demo commands below:

| File | Rows | Columns | Description |
| :--- | ---: | :--- | :--- |
| `output/hn_front_page.csv` | 20 | `id`, `title`, `url`, `author`, `points`, `num_comments`, `created_at` | Deduplicated Hacker News front-page stories from `hn.algolia.com` (with HN item fallback URLs for text/Ask HN posts). |
| `output/books_sample.csv` | 40 | `title`, `price_gbp`, `rating`, `availability`, `product_url`, `source_page` | 2 pages of book listings scraped from `books.toscrape.com` with numeric GBP prices and 1–5 ratings. |
| `output/messy_sample_leads.csv` | 6 | `Full Name `, `Email Address`, `Phone`, `Company` | Synthetic messy input CSV with extra spaces, inconsistent casing, formatted phones, duplicates, and bad/missing emails. |
| `output/clean_leads.csv` | 2 | `full_name`, `email_address`, `phone`, `company` | Cleaned, normalized, deduplicated valid leads (kept the richest record per email). |
| `output/rejected_rows.csv` | 2 | `full_name`, `email_address`, `phone`, `company`, `reason` | Quarantined rows flagged with `invalid_email_format` or `missing_email`. |

### Lead Cleaning Preview (`csv_cleaner.py --demo`)

**Input (`output/messy_sample_leads.csv` — 6 rows):**

```csv
Full Name ,Email Address,Phone,Company
  RAHUL VERMA ,Rahul.Verma@Example.com ,+91 98765-43210,hyd homes
Rahul Verma,rahul.verma@example.com,,
priya nair,priya@agency.in,99887 76655,PixelCo
Bad Email Lead,not-an-email,9123456789,TestCo
Missing Email,,123,NoMail LLP
priya nair,priya@agency.in,9988776655,PixelCo
```

**Cleaned Output (`output/clean_leads.csv` — 2 rows):**

```csv
full_name,email_address,phone,company
Rahul Verma,rahul.verma@example.com,+919876543210,Hyd Homes
Priya Nair,priya@agency.in,9988776655,PixelCo
```

**Rejected Rows (`output/rejected_rows.csv` — 2 rows):**

```csv
full_name,email_address,phone,company,reason
Bad Email Lead,not-an-email,9123456789,TestCo,invalid_email_format
Missing Email,,,NoMail LLP,missing_email
```

---

## Setup & Usage

### 1. Create a Virtual Environment & Install Dependencies

**Windows (PowerShell — call `.venv\Scripts\*.exe` directly to avoid execution-policy issues):**

```powershell
python -m venv .venv
.venv\Scripts\pip.exe install -r requirements.txt
```

**macOS / Linux:**

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

### 2. Run the Scrapers & CSV Cleaner

**Windows (PowerShell):**

```powershell
.venv\Scripts\python.exe scraper.py --mode api --out output/hn_front_page.csv
.venv\Scripts\python.exe scraper.py --mode html --pages 2 --out output/books_sample.csv
.venv\Scripts\python.exe csv_cleaner.py --demo --out output
```

**macOS / Linux:**

```bash
.venv/bin/python scraper.py --mode api --out output/hn_front_page.csv
.venv/bin/python scraper.py --mode html --pages 2 --out output/books_sample.csv
.venv/bin/python csv_cleaner.py --demo --out output
```

To clean your own `.csv` or `.xlsx` spreadsheet:

```powershell
.venv\Scripts\python.exe csv_cleaner.py --input path/to/your_leads.xlsx --out output
```

---

## Importing the n8n Workflow (`lead_webhook_to_sheet.json`)

1. Start n8n locally (`npx n8n`) or open your hosted n8n workspace.
2. Create a new workflow and choose **Import from File** (selecting `lead_webhook_to_sheet.json`) or paste the JSON directly onto the canvas.
3. Open the **Append to Google Sheets** node, attach your Google Sheets OAuth2 credential, and pick your target spreadsheet and sheet tab. *(No credentials, API keys, or tokens are committed in this repository.)*
4. Click **Listen for test event** (or activate the workflow) and POST a test lead to `/webhook-test/new-lead` (or `/webhook/new-lead` when active).
