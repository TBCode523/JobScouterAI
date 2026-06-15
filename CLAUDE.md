# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Set up environment
python -m venv .venv
.venv\Scripts\activate        # Windows PowerShell
source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt

# Run the workflow (manual trigger)
python main.py

# Verify connectivity (Google Sheets, Anthropic API, resume)
python tests/test.py
```

## Architecture

The app runs one of two workflows selected by `USE_AI_MATCHING` in `.env`. The entry point is `main.py:run_workflow()`.

### Shared base (`src/workflows/base.py`)

`BaseWorkflow` defines the common loop:

1. **Scrape** — `scrape_all()` calls `scrape_linkedin_jobs()` for each term in `SEARCH_TERMS` and concatenates results into a DataFrame.
2. **Deduplicate** — `dedup_jobs()` (from `src/utils/dedup.py`) drops duplicates keyed on Title + normalised Company.
3. **Export** — `export()` is abstract; each workflow implements its own output.

### NoMatchingWorkflow (`USE_AI_MATCHING=False`)

Exports scraped jobs to a JSON file (`output/jobs_for_review_YYYY-MM-DD.json`) and optionally to a Google Sheets tab (`"Scraped Jobs YYYY-MM-DD"`). The JSON is structured for manual upload to an AI chat interface (Claude.ai, ChatGPT, etc.) for resume-based ranking without an API key.

### AIWorkflow (`USE_AI_MATCHING=True`)

Scores each job against the user's resume via the Anthropic API (`claude-haiku-4-5`), adds `Match Status` (High / Medium / Low Match), `Matched Factors`, and `Gaps` columns, then exports to a CSV (`output/job_matcher_results_YYYY-MM-DD.csv`) and optionally to a Google Sheets tab (`"Matched Jobs YYYY-MM-DD"`) with conditional colour formatting. The CSV is cumulative — re-runs on the same day merge and dedup rather than overwrite.

### Data model

All data is passed as pandas DataFrames with Title Case column names throughout the pipeline:
`Title`, `Company`, `Location`, `Industry`, `Compensation`, `Description`, `URL`, `Posted Time`, `Scraped Time`, `Job ID`, `Source`

AIWorkflow adds: `Match Status`, `Matched Factors`, `Gaps`

### Key files

| File | Purpose |
| --- | --- |
| `main.py` | Entry point; `load_dotenv()` must run before any `src` import |
| `src/config.py` | All env var definitions; `SEARCH_TERMS` raises `ValueError` if unset |
| `src/workflows/base.py` | Abstract base: scrape → dedup → export loop |
| `src/workflows/ai_workflow.py` | Anthropic scoring + CSV/Sheets export |
| `src/workflows/no_matching_workflow.py` | JSON/Sheets export, no AI |
| `src/scrapers/linkedin.py` | LinkedIn guest API scraper (`scrape_linkedin_jobs`) |
| `src/utils/dedup.py` | `dedup_jobs()` — Title + Company deduplication |
| `src/utils/exporter.py` | `export_jobs_for_review()` — JSON file export |
| `src/utils/resume_parser.py` | `parse_resume_text()` — PDF text extraction via pdfplumber |
| `src/utils/google_sheets_operations.py` | `write_to_sheet()`, `sheets_configured()` |
| `tests/test.py` | Connectivity checker for Google Sheets, resume, and Anthropic API |

### Adding a new scraper

1. Create `src/scrapers/<name>.py` with a `scrape_<name>_jobs(search_term, since_hours) -> pd.DataFrame` function returning Title Case columns matching the schema above.
2. Call it from `BaseWorkflow.scrape_all()` in `src/workflows/base.py`.

### Configuration

`src/config.py` reads all env vars at import time — `load_dotenv()` in `main.py` must execute before `src.config` is imported.

Key variables: `SEARCH_TERMS` (required), `USE_AI_MATCHING`, `ANTHROPIC_API_KEY`, `RESUME_PATH`, `GOOGLE_SHEETS_CREDENTIALS_PATH`, `GOOGLE_SHEETS_SPREADSHEET_ID`, `SEARCH_LOCATION`, `MAX_PAGES`, `SCRAPE_SINCE_HOURS`, `SCORING_PROMPT`.
