"""Loaders for REAL public datasets placed in ml/datasets/raw/.

Supported inputs (drop the files in ml/datasets/raw/ and re-run the pipeline):

* Job postings CSV (Kaggle-style). Column names are matched flexibly, e.g. the
  "LinkedIn Job Postings 2023-2024" dataset (postings.csv: title, company_name,
  location, description, min_salary, max_salary, pay_period, currency,
  formatted_experience_level, listed_time, job_posting_url) or any CSV with
  title / company / location / description / date columns.
  Name the file `postings*.csv`.
* O*NET "Technology Skills.txt" (tab separated) - used to extend the alias
  table with O*NET example product names mapped to our canonical skills.
* ESCO `skills_en.csv` - altLabels for skills aligned via `esco` labels.

Every real record keeps `is_synthetic=False` and a `source` naming the file,
so provenance is never mixed with the synthetic demo corpus.
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

import pandas as pd

from ml.config import PROCESSED_DIR, RAW_DIR
from ml.nlp.taxonomy import SKILLS

_COLS = {
    "title": ["title", "job_title", "jobtitle", "position", "job title"],
    "company": ["company_name", "company", "employer", "organization"],
    "location": ["location", "job_location", "city", "candidate_required_location"],
    "description": ["description", "job_description", "jobdescription", "job_desc", "text", "full_description"],
    "date": ["listed_time", "original_listed_time", "date_posted", "posted_date", "publication_date", "date", "created_at"],
    "url": ["job_posting_url", "url", "link", "application_url"],
    "level": ["formatted_experience_level", "experience_level", "seniority", "seniority_level"],
    "salary_min": ["min_salary", "salary_min", "minimum_salary"],
    "salary_max": ["max_salary", "salary_max", "maximum_salary"],
    "currency": ["currency", "salary_currency"],
    "pay_period": ["pay_period"],
    "industry": ["industry", "industries", "sector"],
}

ROLE_RULES = [
    ("AI Engineer", r"\b(ai engineer|genai|llm|generative ai|applied ai|prompt)\b"),
    ("ML Engineer", r"\b(machine learning engineer|ml engineer|mlops|ml ops|deep learning engineer)\b"),
    ("Data Scientist", r"\b(data scien|applied scientist|research scientist|quantitative analyst)"),
    ("Data Engineer", r"\b(data engineer|analytics engineer|etl developer|big data)\b"),
    ("BI Developer", r"\b(bi developer|business intelligence|power bi|tableau developer|bi engineer)\b"),
    ("Data Analyst", r"\b(data analyst|business analyst|product analyst|analytics|reporting analyst)\b"),
    ("DevOps Engineer", r"\b(devops|site reliability|sre|platform engineer|release engineer)\b"),
    ("Cloud Engineer", r"\b(cloud (engineer|architect)|solutions architect|aws engineer|azure engineer)\b"),
    ("Security Engineer", r"\b(security|cyber|soc analyst|penetration|infosec)\b"),
    ("Software Engineer", r"\b(software|developer|programmer|backend|back-end|frontend|front-end|full[- ]?stack|engineer)\b"),
]
LEVEL_MAP = {"internship": "Entry", "entry level": "Entry", "associate": "Entry", "mid-senior level": "Senior",
             "director": "Lead", "executive": "Lead", "senior": "Senior", "lead": "Lead", "junior": "Entry", "mid": "Mid"}
TO_USD = {"USD": 1.0, "INR": 0.012, "GBP": 1.27, "EUR": 1.08, "CAD": 0.73, "SGD": 0.74, "AUD": 0.66}
ANNUAL = {"YEARLY": 1, "MONTHLY": 12, "WEEKLY": 52, "HOURLY": 2080, "BIWEEKLY": 26}


def normalize_role(title: str) -> str | None:
    t = (title or "").lower()
    for role, pat in ROLE_RULES:
        if re.search(pat, t):
            return role
    return None


def _pick(df: pd.DataFrame, key: str):
    lower = {c.lower(): c for c in df.columns}
    for c in _COLS[key]:
        if c in lower:
            return lower[c]
    return None


def _parse_date(v):
    if pd.isna(v):
        return None
    if isinstance(v, (int, float)) and v > 1e11:  # epoch ms
        return datetime.utcfromtimestamp(v / 1000).date()
    try:
        return pd.to_datetime(v).date()
    except Exception:  # noqa: BLE001
        return None


def load_postings_csv(path: Path, limit: int | None = None, tech_only: bool = True) -> list[dict]:
    df = pd.read_csv(path, nrows=limit, low_memory=False)
    c = {k: _pick(df, k) for k in _COLS}
    if not c["title"] or not c["description"]:
        raise ValueError(f"{path.name}: need at least title and description columns, found {list(df.columns)[:15]}")
    out = []
    for i, r in df.iterrows():
        role = normalize_role(str(r[c["title"]]))
        if tech_only and role is None:
            continue
        d = _parse_date(r[c["date"]]) if c["date"] else None
        if d is None:
            continue
        smin = r[c["salary_min"]] if c["salary_min"] else None
        smax = r[c["salary_max"]] if c["salary_max"] else None
        cur = (r[c["currency"]] if c["currency"] and not pd.isna(r[c["currency"]]) else "USD")
        mult = ANNUAL.get(str(r[c["pay_period"]]).upper(), 1) if c["pay_period"] else 1
        usd = None
        if smin is not None and not pd.isna(smin) and smax is not None and not pd.isna(smax):
            usd = (float(smin) + float(smax)) / 2 * mult * TO_USD.get(str(cur), 1.0)
        lvl = str(r[c["level"]]).lower() if c["level"] and not pd.isna(r[c["level"]]) else ""
        loc = str(r[c["location"]]) if c["location"] else "Unknown"
        out.append({
            "external_id": f"{path.stem}-{i}", "title": str(r[c["title"]])[:200], "role": role or "Other",
            "company": str(r[c["company"]]) if c["company"] and not pd.isna(r[c["company"]]) else "Unknown",
            "industry": str(r[c["industry"]]) if c["industry"] and not pd.isna(r[c["industry"]]) else None,
            "company_size": None, "location": loc[:120], "country": loc.split(",")[-1].strip() if "," in loc else None,
            "remote": "remote" in loc.lower(), "experience_level": LEVEL_MAP.get(lvl, "Mid" if lvl else None),
            "min_years": None, "salary_min": None if usd is None else float(smin), "salary_max": None if usd is None else float(smax),
            "salary_currency": None if usd is None else str(cur), "salary_usd_annual": usd,
            "posted_date": d.isoformat(), "source": f"dataset:{path.name}",
            "source_url": str(r[c["url"]]) if c["url"] and not pd.isna(r[c["url"]]) else None,
            "is_synthetic": False, "description": str(r[c["description"]]),
        })
    return out


def load_raw_postings() -> list[dict]:
    rows: list[dict] = []
    for p in sorted(RAW_DIR.glob("postings*.csv")):
        rows += load_postings_csv(p)
    return rows


def build_taxonomy_extensions() -> dict:
    """Map O*NET / ESCO labels onto canonical skills -> processed/taxonomy_extensions.json."""
    ext: dict[str, set] = {}
    onet = RAW_DIR / "Technology Skills.txt"
    if onet.exists():
        df = pd.read_csv(onet, sep="\t")
        by_title = {s.onet: s.name for s in SKILLS if s.onet}
        for _, r in df.iterrows():
            canon = by_title.get(r.get("Commodity Title")) or by_title.get(r.get("Example"))
            if canon:
                ext.setdefault(canon, set()).add(str(r["Example"]).lower())
    esco = RAW_DIR / "skills_en.csv"
    if esco.exists():
        df = pd.read_csv(esco)
        by_label = {s.esco.lower(): s.name for s in SKILLS if s.esco}
        for _, r in df.iterrows():
            canon = by_label.get(str(r.get("preferredLabel", "")).lower())
            if canon and isinstance(r.get("altLabels"), str):
                for a in r["altLabels"].split("\n"):
                    if 2 < len(a) < 40:
                        ext.setdefault(canon, set()).add(a.strip().lower())
    data = {k: sorted(v) for k, v in ext.items()}
    (PROCESSED_DIR / "taxonomy_extensions.json").write_text(json.dumps(data, indent=2))
    return data
