from datetime import datetime

import pandas as pd
import anthropic

from ..utils.google_sheets_operations import write_to_sheet, sheets_configured

from ..config import ANTHROPIC_API_KEY, OUTPUT_PATH, RESUME_PATH, SCORING_PROMPT
from ..utils.resume_parser import parse_resume_text
from ..utils.dedup import dedup_jobs
from .base import BaseWorkflow


class AIWorkflow(BaseWorkflow):
    def __init__(self):
        super().__init__()
        self.resume_text = parse_resume_text(RESUME_PATH)
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY, max_retries=3)

    def match_row(self, row: pd.Series) -> tuple[str, str]:
        if not ANTHROPIC_API_KEY:
            raise ValueError(
                "USE_AI_MATCHING is True but ANTHROPIC_API_KEY is not set. "
                "Export ANTHROPIC_API_KEY as an environment variable."
            )
        print(f"[AI] Scoring: {row['Title']} @ {row['Company']}")
        resume_block = {"type": "text", "text": f"## Resume\n{self.resume_text}", "cache_control": {"type": "ephemeral"}}
        job_block = {
            "type": "text",
            "text": (
                f"\n\n## Job posting\n"
                f"Title: {row['Title']}\n"
                f"Company: {row['Company']}\n"
                f"Industry: {row['Industry']}\n"
                f"Description:\n{row['Description']}"
            ),
        }
        messages = [{"role": "user", "content": [resume_block, job_block]}]

        message = self.client.messages.create(
            model="claude-haiku-4-5",
            max_tokens=200,
            system=SCORING_PROMPT,
            messages=messages,
        )
        raw = message.content[0].text.strip()

        input_token_count = message.usage.input_tokens
        output_token_count = message.usage.output_tokens
        print(f'input token count:{input_token_count}')
        print(f'output token count: {output_token_count}')

        if message.stop_reason == "max_tokens":
            print(f"[AI] WARNING: response truncated for {row['Title']} @ {row['Company']}")

        label = "Low Match"
        for line in raw.splitlines():
            if line.lower().startswith("rating:"):
                value = line.split(":", 1)[1].strip()
                if value in {"High Match", "Medium Match", "Low Match"}:
                    label = value
                break

        print(f"[AI]   → {label}")
        return label, raw

    def match_jobs(self, df: pd.DataFrame) -> pd.DataFrame:
        print(f"[AI] Scoring {len(df)} job(s)…")
        df = df.copy()
        results = df.apply(self.match_row, axis=1)
        df.insert(0, 'Match Status', results.apply(lambda x: x[0]))
        df.insert(1, 'Match Reason', results.apply(lambda x: x[1]))
        counts = df["Match Status"].value_counts().to_dict()
        print(f"[AI] Results — High: {counts.get('High Match', 0)}, Medium: {counts.get('Medium Match', 0)}, Low: {counts.get('Low Match', 0)}")
        return df

    def export(self, df: pd.DataFrame) -> None:
        super().export(df)
        date_str = self.start_datetime.strftime('%Y-%m-%d')
        path = OUTPUT_PATH / f"job_matcher_results_{date_str}.csv"
        if path.exists():
            existing = pd.read_csv(path)
            combined = pd.concat([existing, df], ignore_index=True)
            df = dedup_jobs(combined)
            print(f"[Export] Merged with existing CSV; {len(df)} unique job(s) total.")
        df.to_csv(path, index=False)
        if sheets_configured():
            sheet_name = f"Matched Jobs {self.start_datetime.strftime('%Y-%m-%d')}"
            write_to_sheet(df, worksheet_name=sheet_name)


    def start(self) -> None:
        super().start()

        matched_df = self.match_jobs(self.jobs_df)
        self.export(matched_df)
        current_time = datetime.now()
        elapsed = (current_time - self.start_datetime).seconds
        print(f"[Workflow] {type(self).__name__} completed in {elapsed}s.")
