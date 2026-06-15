from pathlib import Path

import pdfplumber


def parse_resume_text(resume_path: Path) -> str:
    if not resume_path.is_file():
        raise FileNotFoundError(
            f"Resume not found at '{resume_path}'. Set RESUME_PATH in .env."
        )
    with pdfplumber.open(resume_path) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)
