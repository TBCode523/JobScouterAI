from abc import ABC, abstractmethod
from datetime import datetime

import pandas as pd

from ..config import SEARCH_TERMS, SCRAPE_SINCE_HOURS
from ..scrapers.linkedin import scrape_linkedin_jobs
from ..utils.dedup import dedup_jobs


class BaseWorkflow(ABC):
    def __init__(self):
        self.jobs_df = pd.DataFrame()
        self.start_datetime = datetime.now()

    def scrape_all(self) -> pd.DataFrame:
        print(f"[Scrape] Starting scrape for {len(SEARCH_TERMS)} term(s): {', '.join(SEARCH_TERMS)}")
        frames = []
        for term in SEARCH_TERMS:
            try:
                df = scrape_linkedin_jobs(search_term=term, since_hours=SCRAPE_SINCE_HOURS)
                if not df.empty:
                    frames.append(df)
                else:
                    print(f"[Scrape] No results for '{term}'")
            except Exception as e:
                print(f"[Scrape] ERROR scraping '{term}': {e}")

        if not frames:
            print("[Scrape] No jobs found across all search terms.")
            return pd.DataFrame()

        combined = pd.concat(frames, ignore_index=True)
        print(f"[Scrape] {len(combined)} job(s) collected across all search terms.")
        return combined

    @abstractmethod
    def export(self, df: pd.DataFrame) -> None:
        if df.empty:
            print("No jobs found.")
            return


    def start(self) -> None:
        print(f"[Workflow] {type(self).__name__} started at {self.start_datetime.strftime('%H:%M:%S')}")
        scraped_df = self.scrape_all()
        before = len(scraped_df)
        deduped_df = dedup_jobs(scraped_df)
        dropped = before - len(deduped_df)
        if dropped:
            dropped_keys = set(scraped_df.apply(lambda r: f"{r['Title']} @ {r['Company']}", axis=1)) - \
                           set(deduped_df.apply(lambda r: f"{r['Title']} @ {r['Company']}", axis=1))
            for key in sorted(dropped_keys):
                print(f"[Dedup] Dropped duplicate: {key}")
        print(f"[Dedup] {len(deduped_df)} unique jobs after dedup ({dropped} dropped).")
        self.jobs_df = deduped_df
