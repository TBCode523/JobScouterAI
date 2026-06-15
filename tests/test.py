"""
JobScouterAI connectivity check.
Run from the project root: python tests/test.py
"""
import os
from pathlib import Path

# Load .env from project root so the script works without activating the venv manually
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:
    pass


# ── helpers ──────────────────────────────────────────────────────────────────

def ok(msg: str) -> None:
    print(f"    ✓ {msg}")

def fail(msg: str) -> None:
    print(f"    ✗ {msg}")

def section(title: str) -> None:
    print(f"\n[{title}]")


# ── individual tests ──────────────────────────────────────────────────────────

def test_google_sheets() -> bool:
    section("Google Sheets")

    creds_path = os.getenv("GOOGLE_SHEETS_CREDENTIALS_PATH", "")
    spreadsheet_id = os.getenv("GOOGLE_SHEETS_SPREADSHEET_ID", "")

    if not creds_path:
        fail("GOOGLE_SHEETS_CREDENTIALS_PATH not set in .env")
        return False
    if not Path(creds_path).exists():
        fail(f"Credentials file not found: {creds_path}")
        return False
    ok("Credentials file found")

    if not spreadsheet_id:
        fail("GOOGLE_SHEETS_SPREADSHEET_ID not set in .env")
        return False
    ok("Spreadsheet ID found")

    try:
        import gspread
        from google.oauth2.service_account import Credentials

        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = Credentials.from_service_account_file(creds_path, scopes=scopes)
        client = gspread.authorize(creds)
        spreadsheet = client.open_by_key(spreadsheet_id)
        ok("Connected to spreadsheet")
    except Exception as e:
        fail(f"Could not connect: {e}")
        return False

    try:
        worksheet = spreadsheet.add_worksheet(title="test1", rows=5, cols=3)
        ok("Created sheet 'test1'")
    except Exception as e:
        fail(f"Could not create sheet: {e}")
        return False

    try:
        worksheet.update([["Name", "Value"], ["ping", "pong"]], "A1")
        ok("Wrote test data")
    except Exception as e:
        fail(f"Could not write data: {e}")
        spreadsheet.del_worksheet(worksheet)
        return False

    try:
        data = worksheet.get_all_values()
        assert data[0] == ["Name", "Value"]
        assert data[1][0] == "ping"
        ok("Read data back successfully")
    except Exception as e:
        fail(f"Could not read data: {e}")
        spreadsheet.del_worksheet(worksheet)
        return False

    try:
        spreadsheet.del_worksheet(worksheet)
        ok("Deleted sheet 'test1'")
    except Exception as e:
        fail(f"Could not delete sheet: {e}")
        return False

    return True


def test_resume() -> bool:
    section("Resume")

    resume_path_str = os.getenv("RESUME_PATH", "")
    if not resume_path_str:
        fail("RESUME_PATH not set in .env")
        return False

    resume_path = Path(resume_path_str)
    if not resume_path.is_file():
        fail(f"Resume file not found: {resume_path}")
        return False
    ok(f"Resume file found: {resume_path.name}")

    try:
        import pdfplumber
        with pdfplumber.open(resume_path) as pdf:
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        if not text.strip():
            fail("Resume parsed but no text extracted — ensure the PDF is text-based, not a scanned image")
            return False
        ok(f"Resume parsed successfully ({len(text.strip())} characters extracted)")
    except Exception as e:
        fail(f"Could not parse resume: {e}")
        return False

    return True


def test_anthropic() -> bool:
    section("Anthropic API")

    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    if not api_key:
        fail("ANTHROPIC_API_KEY not set in .env")
        return False
    ok("API key found")

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        # count_tokens does not generate a response — zero inference cost
        result = client.messages.count_tokens(
            model="claude-haiku-4-5",
            messages=[{"role": "user", "content": "hi"}],
        )
        ok(f"Token count API responded (input_tokens={result.input_tokens}, no cost incurred)")
    except Exception as e:
        fail(f"API call failed: {e}")
        return False

    return True


# ── summary ───────────────────────────────────────────────────────────────────

def workflow_summary(sheets_ok: bool, anthropic_ok: bool, resume_ok: bool) -> None:
    print("\n" + "=" * 48)
    print("  Available Workflows")
    print("=" * 48)
    sheets_note = "writes to Google Sheets" if sheets_ok else "local JSON or CSV only (no Sheets)"

    ai_ready = anthropic_ok and resume_ok
    if ai_ready:
        extra = "writes to Google Sheets" if sheets_ok else "local CSV only (no Sheets)"
        print(f"  ✓ AIWorkflow          — AI-scored jobs, {extra}")
    elif not anthropic_ok:
        print("  ✗ AIWorkflow          — unavailable (ANTHROPIC_API_KEY missing or invalid)")
    else:
        print("  ✗ AIWorkflow          — unavailable (resume missing or unreadable)")

    print(f"  ✓ NoMatchingWorkflow  — scraped jobs, {sheets_note}")

    print()


def main() -> None:
    print("=" * 48)
    print("  JobScouterAI — Tool Connectivity Check")
    print("=" * 48)

    sheets_ok = test_google_sheets()
    resume_ok = test_resume()
    anthropic_ok = test_anthropic()

    workflow_summary(sheets_ok, anthropic_ok, resume_ok)


if __name__ == "__main__":
    main()
