# JobScouterAI

A personal job-hunting workflow that scrapes LinkedIn, deduplicates results, optionally scores each posting against your resume using Claude AI, and exports results to Google Sheets and local files.

---

## How it works

Two workflows are available, selected by the `USE_AI_MATCHING` environment variable.

### NoMatchingWorkflow (`USE_AI_MATCHING=False`)

```
┌─────────────┐     ┌──────────────────────────────┐     ┌──────────┐
│  .env config │────▶│  LinkedIn scrape              │────▶│  Dedup   │
│  SEARCH_TERMS│     │  (one request per search term)│     │  by title│
└─────────────┘     └──────────────────────────────┘     │  + company│
                                                          └─────┬────┘
                                                                │
                          ┌─────────────────────────────────────┤
                          │                                     │
                          ▼                                     ▼
                   ┌─────────────┐                    ┌──────────────────┐
                   │  JSON file  │                    │  Google Sheets   │
                   │  output/    │                    │  "Scraped Jobs   │
                   │  jobs_for_  │                    │   YYYY-MM-DD"    │
                   │  review_    │                    │  (if configured) │
                   │  YYYY-MM-DD │                    └──────────────────┘
                   └──────┬──────┘
                          │
                          ▼  [MANUAL STEP]
                   ┌──────────────────────────────────────────┐
                   │  Upload JSON to an AI chat               │
                   │  (Claude.ai, ChatGPT, etc.) and ask it   │
                   │  to rank jobs against your resume —      │
                   │  no API key required                     │
                   └──────────────────────────────────────────┘
```

> **No API key?** The JSON output is structured so you can paste or upload it directly into any AI chat interface (Claude.ai, ChatGPT, etc.) and prompt it to rank the listings against your resume. This gives you AI-assisted matching without needing an Anthropic API subscription.

### AIWorkflow (`USE_AI_MATCHING=True`)

```
┌─────────────┐     ┌──────────────────────────────┐     ┌──────────┐
│  .env config │────▶│  LinkedIn scrape              │────▶│  Dedup   │
│  SEARCH_TERMS│     │  (one request per search term)│     │  by title│
│  RESUME_PATH │     └──────────────────────────────┘     │  + company│
└─────────────┘                                           └─────┬────┘
                                                                │
                                                                ▼
                                                    ┌───────────────────────┐
                                                    │  Claude AI scoring    │
                                                    │  (claude-haiku-4-5)   │
                                                    │  Resume vs. each job  │
                                                    │  → High / Medium /    │
                                                    │    Low Match          │
                                                    └───────────┬───────────┘
                                                                │
                          ┌─────────────────────────────────────┤
                          │                                     │
                          ▼                                     ▼
                   ┌──────────────┐                   ┌──────────────────┐
                   │  CSV file    │                   │  Google Sheets   │
                   │  output/     │                   │  "Matched Jobs   │
                   │  job_matcher │                   │   YYYY-MM-DD"    │
                   │  _results_   │                   │  colour-coded    │
                   │  YYYY-MM-DD  │                   │  by match level  │
                   └──────────────┘                   └──────────────────┘
```

**Match Status colours in Google Sheets:**

| Status | Colour |
|---|---|
| High Match | Green |
| Medium Match | Yellow |
| Low Match | Red |

---

## Prerequisites

- Python 3.11+
- A LinkedIn account is **not** required — the scraper uses LinkedIn's public guest API
- An [Anthropic API key](https://console.anthropic.com/) (AIWorkflow only)
- A Google Cloud service account with Sheets + Drive API access (optional — local file output works without it)
- A resume in pdf format (AIWorkflow only)
---

## Setup

### 1. Clone and create a virtual environment

```bash
git clone <your-repo-url>
cd JobScouterAI
python -m venv .venv
```

Activate the environment:

```bash
# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Create your `.env` file

Copy the template below and fill in your values:

```env
# ── Required ──────────────────────────────────────────────────────────────────

# Comma-separated job titles to search for
SEARCH_TERMS=Software Engineer,Data Scientist

# ── Workflow selection ────────────────────────────────────────────────────────

# Set to True to enable AI scoring (requires ANTHROPIC_API_KEY and RESUME_PATH)
USE_AI_MATCHING=False

# ── AI Workflow (required when USE_AI_MATCHING=True) ─────────────────────────

ANTHROPIC_API_KEY=sk-ant-...
RESUME_PATH=C:\path\to\your\resume.pdf

# ── Google Sheets (optional) ──────────────────────────────────────────────────

# Path to your Google service account credentials JSON file
GOOGLE_SHEETS_CREDENTIALS_PATH=C:\path\to\credentials.json

# ID of the Google Spreadsheet to write results to
# (found in the spreadsheet URL: docs.google.com/spreadsheets/d/<ID>/edit)
GOOGLE_SHEETS_SPREADSHEET_ID=your-spreadsheet-id

# ── Optional tuning ───────────────────────────────────────────────────────────

# Geographic filter for LinkedIn search (default: United States)
SEARCH_LOCATION=United States

# Number of LinkedIn results pages to scrape per search term (default: 1)
MAX_PAGES=1

# How far back to look for job postings in hours (default: 24)
SCRAPE_SINCE_HOURS=24

# Override the AI scoring prompt (optional — a built-in prompt is used if unset)
# SCORING_PROMPT=You are a recruiter...
```

### 4. Set up Google Sheets (optional)

Skip this section if you only want local file output. You can use this [Google Sheets Tutorial](https://www.youtube.com/watch?v=zCEJurLGFRk) for reference.

1. Go to [Google Cloud Console](https://console.cloud.google.com/) and create a project
2. Enable the **Google Sheets API** and **Google Drive API**
3. Create a **Service Account** and download its JSON key file
4. Open your target spreadsheet and share it with the service account email (Editor access)
5. Set `GOOGLE_SHEETS_CREDENTIALS_PATH` and `GOOGLE_SHEETS_SPREADSHEET_ID` in `.env`

### 5. Verify your setup

```bash
python tests/test.py
```

This checks Google Sheets connectivity (read/write/delete a test sheet) and Anthropic API access at zero cost (token count only — no inference).

Example output:

```
================================================
  JobScouterAI — Tool Connectivity Check
================================================

[Google Sheets]
    ✓ Credentials file found
    ✓ Spreadsheet ID found
    ✓ Connected to spreadsheet
    ✓ Created sheet 'test1'
    ✓ Wrote test data
    ✓ Read data back successfully
    ✓ Deleted sheet 'test1'

[Anthropic API]
    ✓ API key found
    ✓ Token count API responded (input_tokens=8, no cost incurred)

================================================
  Available Workflows
================================================
  ✓ AIWorkflow          — AI-scored jobs, writes to Google Sheets
  ✓ NoMatchingWorkflow  — scraped jobs, writes to Google Sheets
```

---

## Running the Workflow

```bash
python main.py
```

Output files are written to the `output/` folder (created automatically):

| Workflow | File |
|---|---|
| NoMatchingWorkflow | `output/jobs_for_review_YYYY-MM-DD.json` |
| AIWorkflow | `output/job_matcher_results_YYYY-MM-DD.csv` |

The CSV is **cumulative** — if a file for today already exists, new results are merged with existing ones and duplicates are removed before saving.

---

## Project structure

```
JobScouterAI/
├── main.py                          # Entry point
├── requirements.txt
├── .env                             # Your config (not committed)
├── tests/
│   └── test.py                      # Connectivity checker
└── src/
    ├── config.py                    # All env var definitions
    ├── scrapers/
    │   └── linkedin.py              # LinkedIn guest API scraper
    ├── workflows/
    │   ├── base.py                  # Shared scrape → dedup → export loop
    │   ├── ai_workflow.py           # Claude scoring + CSV/Sheets export
    │   └── no_matching_workflow.py  # JSON/Sheets export, no AI
    └── utils/
        ├── dedup.py                 # Title + company deduplication
        ├── exporter.py              # JSON file export
        ├── resume_parser.py         # PDF text extraction
        └── google_sheets_operations.py  # Sheets client + conditional formatting
```

---

## Configuration reference

| Variable | Required | Default | Description |
|---|---|---|---|
| `SEARCH_TERMS` | Yes | — | Comma-separated job titles |
| `USE_AI_MATCHING` | No | `False` | Enable Claude AI scoring |
| `ANTHROPIC_API_KEY` | AIWorkflow | — | Anthropic API key |
| `RESUME_PATH` | AIWorkflow | — | Absolute path to resume PDF |
| `GOOGLE_SHEETS_CREDENTIALS_PATH` | No | — | Path to service account JSON |
| `GOOGLE_SHEETS_SPREADSHEET_ID` | No | — | Target spreadsheet ID |
| `SEARCH_LOCATION` | No | `United States` | LinkedIn location filter |
| `MAX_PAGES` | No | `1` | LinkedIn pages per search term |
| `SCRAPE_SINCE_HOURS` | No | `24` | Lookback window in hours |
| `SCORING_PROMPT` | No | built-in | Custom AI scoring prompt |

---

## Contributing

To add a new job board, create `src/scrapers/<name>.py` with a `scrape_<name>_jobs(search_term: str, since_hours: int) -> pd.DataFrame` function that returns a DataFrame with the standard Title Case columns (`Title`, `Company`, `Location`, `Industry`, `Compensation`, `Description`, `URL`, `Posted Time`, `Scraped Time`, `Job ID`, `Source`), then call it from `BaseWorkflow.scrape_all()` in `src/workflows/base.py` alongside the existing LinkedIn call, and open a PR with notes on any rate limits, auth requirements, or selector fragility.

---

## Roadmap *(draft)*

- **More job boards** — Indeed, Glassdoor, Wellfound (AngelList), Dice, ZipRecruiter, RemoteOK, We Work Remotely
- **Scheduled scraping** — native OS scheduler integration (Windows Task Scheduler / cron) so the workflow runs daily without manual triggering
- **Email digest** — send the day's results to an email address as an alternative to Google Sheets
- **Apply tracking** — persist which jobs were applied to and surface them in a dedicated Sheets tab
