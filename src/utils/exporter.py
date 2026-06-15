from datetime import datetime

import pandas as pd

from ..config import OUTPUT_PATH


def export_jobs_for_review(df: pd.DataFrame) -> None:
    date_str = datetime.now().strftime('%Y-%m-%d')
    path = OUTPUT_PATH / f"jobs_for_review_{date_str}.json"
    cols = [c for c in ["Company", "Title", "Location", "Description", "URL"] if c in df.columns]
    df[cols].to_json(path, orient="records", indent=2, force_ascii=False)
    print(f"{len(df)} jobs exported to {path}")
