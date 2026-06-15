import re
import time
from datetime import datetime
import pandas as pd
import requests
from bs4 import BeautifulSoup

from ..config import SEARCH_LOCATION, MAX_PAGES

SEARCH_URL = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
DETAIL_URL = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{}"

# Matches any two $-prefixed numbers with at most 30 non-$ non-newline chars between them.
# Handles: $153,000—$376,000 / $150,000.00/yr - $220,000.00/yr / $76,000 to $95,000
COMP_RE = re.compile(
    r"\$(\d[\d,]*(?:\.\d+)?[kK]?)"
    r"[^$\n]{0,30}?"
    r"\$(\d[\d,]*(?:\.\d+)?[kK]?)",
    re.IGNORECASE,
)
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/117.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}


def normalize_amount(s: str) -> int:
    s = s.replace(",", "").strip()
    if s.lower().endswith("k"):
        return int(float(s[:-1]) * 1000)
    return int(float(s))


def parse_compensation_from_text(text: str) -> str:
    m = COMP_RE.search(text)
    if not m:
        return ""
    lo = normalize_amount(m.group(1))
    hi = normalize_amount(m.group(2))
    if lo < 1_000 or hi < 1_000:
        return ""

    def fmt(v: int) -> str:
        return f"${v // 1000}K" if v >= 10_000 else f"${v:,}"

    return f"{fmt(lo)} – {fmt(hi)}/yr"


def tpr_from_hours(since_hours: int) -> str:
    if since_hours <= 24:
        return "r86400"
    if since_hours <= 168:
        return "r604800"
    return "r2592000"


def extract_job_id(url: str) -> str | None:
    # URL format: .../jobs/view/job-title-slug-JOBID/?query=...
    path = url.rstrip("/")
    m = re.search(r"-(\d+)$", path)
    return m.group(1) if m else None


def fetch_job_details(job_id: str, session: requests.Session) -> tuple[str, str, str]:
    try:
        resp = session.get(DETAIL_URL.format(job_id), timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        desc_el = (
            soup.select_one("div.show-more-less-html__markup")
            or soup.select_one("div[class*='description__text']")
        )
        description = desc_el.get_text(separator="\n", strip=True) if desc_el else ""

        if not description:
            print(f"[LinkedIn] No description for job {job_id} — selector drift or auth wall")

        salary_el = soup.select_one("div.salary, [class*='salary']")
        html_comp = salary_el.get_text(strip=True) if salary_el else ""
        compensation = html_comp or parse_compensation_from_text(description)

        industry = ""
        for item in soup.select("li.description__job-criteria-item"):
            header = item.select_one("h3.description__job-criteria-subheader")
            if header and "industries" in header.get_text(strip=True).lower():
                span = item.select_one("span.description__job-criteria-text")
                industry = span.get_text(strip=True) if span else ""
                break

        return description, compensation, industry
    except Exception as e:
        print(f"[LinkedIn] Failed to fetch details for job {job_id}: {type(e).__name__}: {e}")
        return "", "", ""


def scrape_linkedin_jobs(search_term: str = "Software Engineer", since_hours: int = 24) -> pd.DataFrame:
    session = requests.Session()
    session.headers.update(HEADERS)

    print(f"[LinkedIn] Scraping '{search_term}' (last {since_hours}h, up to {MAX_PAGES} pages)…")

    # Card-level fields — one entry per job card
    titles, companies, locations, urls, posted_times, scraped_times = [], [], [], [], [], []

    for page in range(MAX_PAGES):
        params = {
            "start": page * 25,
            "keywords": search_term,
            "location": SEARCH_LOCATION,
            "f_WT": 2,
            "f_TPR": tpr_from_hours(since_hours),
        }
        try:
            resp = session.get(SEARCH_URL, params=params, timeout=20)
            resp.raise_for_status()
        except Exception as e:
            print(f"[LinkedIn] ERROR: Search request failed (page {page}): {e}")
            break

        soup = BeautifulSoup(resp.text, "html.parser")
        cards = soup.select("li > div.base-card")
        if not cards:
            print(f"[LinkedIn] Page {page}: no cards found — stopping pagination.")
            break
        print(f"[LinkedIn] Page {page}: {len(cards)} card(s) found.")

        for card in cards:
            title_el = card.select_one("[class*='_title']")
            url_el = card.select_one("a[class*='_full-link']")
            company_el = card.select_one("[class*='_subtitle']")
            location_el = card.select_one("[class*='_location']")
            date_el = card.select_one("time[class*='listdate']")

            title = title_el.get_text(strip=True) if title_el else ""
            company = company_el.get_text(strip=True) if company_el else ""
            if not title or not company:
                continue

            posted_time = ""
            if date_el and date_el.get("datetime"):
                try:
                    posted_time = date_el["datetime"]
                except ValueError:
                    print("Value error for posted")

            titles.append(title)
            companies.append(company)
            locations.append(location_el.get_text(strip=True) if location_el else "")
            urls.append(str(url_el.get("href", "")).strip().split("?")[0] if url_el else "")
            posted_times.append(posted_time)
            scraped_times.append(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

        if page < MAX_PAGES - 1:
            time.sleep(0.5)

    if not titles:
        print(f"[LinkedIn] No results for '{search_term}'.")
        return pd.DataFrame()

    # Detail-level fields — fetched per URL
    job_ids, industries, compensations, descriptions = [], [], [], []
    print(f"[LinkedIn] Fetching details for {len(urls)} job(s)…")
    for i, url in enumerate(urls, 1):
        job_id = extract_job_id(url) or ""
        if job_id:
            print(f"[LinkedIn] ({i}/{len(urls)}) Fetching job {job_id}")
            desc, comp, industry = fetch_job_details(job_id, session)
        else:
            print(f"[LinkedIn] ({i}/{len(urls)}) Could not extract job ID from URL: {url}")
            desc, comp, industry = "", "", ""
        job_ids.append(job_id)
        industries.append(industry)
        compensations.append(comp)
        descriptions.append(desc)
        time.sleep(1.5)

    # Column order is controlled here — reorder keys to reorder columns
    df = pd.DataFrame({
        "Title":        titles,
        "Company":      companies,
        "Location":     locations,
        "Industry":     industries,
        "Compensation": compensations,
        "Description":  descriptions,
        "URL":          urls,
        "Posted Time":  posted_times,
        "Scraped Time": scraped_times,
        "Job ID":       job_ids,
        "Source":       ["linkedin"] * len(titles),
    })

    print(f"[LinkedIn] '{search_term}': {len(df)} jobs found.")
    return df
