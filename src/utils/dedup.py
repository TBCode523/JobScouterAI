import re

import pandas as pd


def normalize_company(name: str) -> str:
    name = name.lower().strip()
    name = re.sub(r"\b(inc\.?|llc\.?|ltd\.?|corp\.?|co\.?)$", "", name).strip()
    name = re.sub(r"\(.*?\)", "", name).strip()
    name = re.sub(r"\s+", " ", name)
    return name


def dedup_jobs(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    ranked = df.copy()
    ranked["_key"] = (
        ranked["Title"].str.lower().str.strip()
        + "|" + ranked["Company"].apply(normalize_company)
    )

    duplicates = ranked[ranked.duplicated(subset="_key", keep="first")]
    for _, row in duplicates.iterrows():
        print(f"[Dedup] Dropping duplicate: {row['Title']} @ {row['Company']}")
    if not duplicates.empty:
        print(f"[Dedup] {len(duplicates)} duplicate(s) removed.")

    ranked = ranked.drop_duplicates(subset="_key", keep="first")
    return ranked.drop(columns=["_key"]).reset_index(drop=True)
