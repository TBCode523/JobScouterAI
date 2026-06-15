from datetime import datetime

import pandas as pd

from .base import BaseWorkflow
from ..utils.exporter import export_jobs_for_review
from ..utils.google_sheets_operations import write_to_sheet, sheets_configured


class NoMatchingWorkflow(BaseWorkflow):
    def __init__(self):
        super().__init__()

    def start(self) -> None:
        super().start()
        self.export(self.jobs_df)
        if sheets_configured():
            sheet_name = f"Scraped Jobs {self.start_datetime.strftime('%Y-%m-%d')}"
            write_to_sheet(self.jobs_df, worksheet_name=sheet_name)
        current_time = datetime.now()
        elapsed = (current_time - self.start_datetime).seconds
        print(f"[Workflow] {type(self).__name__} completed in {elapsed}s.")

    def export(self, df: pd.DataFrame) -> None:
        super().export(df)
        export_jobs_for_review(df)
