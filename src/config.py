import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PATH = PROJECT_ROOT / "output"
RESUME_PATH = Path(os.getenv("RESUME_PATH", "")).resolve()
MAX_PAGES: int = int(os.getenv("MAX_PAGES", 1))
SCRAPE_SINCE_HOURS: int = int(os.getenv("SCRAPE_SINCE_HOURS", "24"))
search_terms_raw = os.getenv("SEARCH_TERMS")
if not search_terms_raw:
    raise ValueError(
        "SEARCH_TERMS is not set. Add it to .env — e.g. SEARCH_TERMS=Software Engineer,Data Scientist"
    )
SEARCH_TERMS: list[str] = [t.strip() for t in search_terms_raw.split(",") if t.strip()]
SEARCH_LOCATION: str = os.getenv("SEARCH_LOCATION", "United States")
USE_AI_MATCHING: bool = os.getenv("USE_AI_MATCHING", "False").lower() == "true"

SCORING_PROMPT: str = os.getenv("SCORING_PROMPT", """
You are an expert technical recruiter evaluating software engineering candidates.
Given a resume and a job posting, assess fit across four dimensions:

1. Seniority alignment — does the candidate's level match the role?
2. Years of experience — do they meet the stated minimum?
3. Core skills coverage — what % of required technical skills do they demonstrate?
4. Domain/industry fit — is their background relevant to this industry?

Scoring rubric:
  High Match   — majority of dimensions strong; candidate is a natural fit
  Medium Match — mixed; candidate meets some requirements but has notable gaps
  Low Match    — significant mismatch in level, skills, or experience

Reply in EXACTLY this format (no extra text):
Rating: <High Match|Medium Match|Low Match>
Matched: <comma-separated list of matching factors>
Gaps: <comma-separated list of gaps or "None">
""")

ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
GOOGLE_SHEETS_CREDENTIALS_PATH: str = os.getenv("GOOGLE_SHEETS_CREDENTIALS_PATH", "")
GOOGLE_SHEETS_SPREADSHEET_ID: str = os.getenv("GOOGLE_SHEETS_SPREADSHEET_ID", "")
