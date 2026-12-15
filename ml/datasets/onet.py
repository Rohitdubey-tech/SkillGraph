"""O*NET reference data (REAL, public): occupation -> software/technology examples.

Source: O*NET 31.1 Database, "Software Skills" (formerly "Technology Skills"),
https://www.onetcenter.org/dl_files/database/db_31_1_csv/software_skills.csv
Attribution (required by CC BY 4.0): includes information from the O*NET 31.1
Database by the U.S. Department of Labor, Employment and Training
Administration (USDOL/ETA), used under the CC BY 4.0 license. O*NET(R) is a
trademark of USDOL/ETA. SkillGraph has modified the data (mapped examples onto
its own skill taxonomy); USDOL/ETA has not approved, endorsed or tested these
modifications.

What it is used for
  * alias enrichment - O*NET product names mapped onto canonical skills
  * per-skill external evidence - how many occupations list the skill, and how
    often O*NET flags it as a Hot Technology / In Demand
  * role validation - our market-derived role profiles are compared with the
    technology lists of the matching O*NET occupations
It is NOT job-posting data and never enters demand, trend or forecast numbers.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict

import pandas as pd

from ml.config import PROCESSED_DIR, RAW_DIR
from ml.nlp.extractor import find_skill_spans
from ml.nlp.taxonomy import SKILL_BY_NAME, alias_table

VERSION = "31.1"
URL = "https://www.onetcenter.org/dl_files/database/db_31_1_csv/software_skills.csv"
ATTRIBUTION = ("Includes information from the O*NET 31.1 Database by the U.S. Department of Labor, Employment and "
               "Training Administration (USDOL/ETA), used under the CC BY 4.0 license. Modified by SkillGraph "
               "(mapped onto its skill taxonomy); USDOL/ETA has not approved, endorsed or tested these modifications.")
FILENAMES = ["onet_software_skills.csv", "software_skills.csv"]

# SkillGraph job family -> reference O*NET-SOC occupations
ROLE_SOC = {
    "Data Scientist": ["15-2051.00"],
    "Data Analyst": ["15-2051.01", "15-2041.00"],
    "BI Developer": ["15-2051.01", "15-1243.01"],
    "ML Engineer": ["15-2051.00", "15-1221.00"],
    "AI Engineer": ["15-1221.00"],
    "Data Engineer": ["15-1243.00", "15-1243.01"],
    "Software Engineer": ["15-1252.00", "15-1254.00"],
    "DevOps Engineer": ["15-1299.08", "15-1244.00"],
    "Cloud Engineer": ["15-1299.08", "15-1241.00"],
    "Security Engineer": ["15-1212.00"],
}
TOOL_KINDS = {"language", "framework", "tool", "platform"}  # what an O*NET software list can contain
_VENDOR = re.compile(r"\b(microsoft|amazon|apache|google|ibm|oracle|the|software|inc|corporation|systems?)\b", re.I)


def raw_path():
    for n in FILENAMES:
        p = RAW_DIR / n
        if p.exists():
            return p
    return None


def map_example(example: str, table: dict[str, str]) -> list[str]:
    """Map an O*NET workplace example to canonical skills (empty if not confident)."""
    key = example.strip().lower()
    if key in table:
        return [table[key]] if SKILL_BY_NAME[table[key]].kind != "soft" else []
    # O*NET convention "Long Name ACRONYM" ("Structured query language SQL", "Amazon Elastic Compute Cloud EC2"):
    # a trailing upper-case token that is itself an alias identifies the skill
    last = example.split()[-1] if example.split() else ""
    if len(example.split()) > 1 and last.isupper() and last.lower() in table:
        canon = table[last.lower()]
        return [canon] if SKILL_BY_NAME[canon].kind != "soft" else []
    # a span that is only a vendor name ("Oracle" in "Oracle PeopleSoft") is not evidence of a skill; soft
    # skills are never inferred from software names ("hazard communication software"), and a match inside a
    # hyphenated word ("three-dimensional modeling") does not count
    spans = [sp for sp in find_skill_spans(example)
             if _VENDOR.sub("", sp[3]).strip() and SKILL_BY_NAME[sp[2]].kind != "soft"
             and (sp[0] == 0 or example[sp[0] - 1] != "-")]
    if not spans:
        return []
    core = re.sub(r"\s+", " ", _VENDOR.sub(" ", example)).strip()
    matched = sum(len(re.sub(r"\s+", " ", _VENDOR.sub(" ", sp[3])).strip()) for sp in spans)
    if not core or matched / max(len(core), 1) < 0.6:
        return []  # e.g. "JavaScript Object Notation JSON" is not JavaScript
    return sorted({c[2] for c in spans})


def build() -> dict | None:
    path = raw_path()
    if path is None:
        return None
    df = pd.read_csv(path)
    df = df.rename(columns={"Workplace Example": "example", "O*NET-SOC Code": "soc", "Title": "title",
                            "Hot Technology": "hot", "In Demand": "in_demand", "Example": "example"})
    table = alias_table()
    mapping = {ex: map_example(ex, table) for ex in df["example"].dropna().unique()}
    df["skills"] = df["example"].map(mapping)
    m = df.explode("skills").dropna(subset=["skills"])

    skills = {}
    for sk, g in m.groupby("skills"):
        occ = g.drop_duplicates("soc")
        skills[sk] = {
            "examples": sorted(g["example"].unique().tolist())[:12],
            "occupations": int(occ.shape[0]),
            "hot_share": round(float((occ["hot"] == "Y").mean()), 3),
            "in_demand_occupations": int((occ["in_demand"] == "Y").sum()),
            # computer & mathematical occupations (SOC 15-) first, then In Demand, then Hot
            "top_occupations": occ.assign(t=occ["soc"].str.startswith("15-"), d=(occ["in_demand"] == "Y"), h=(occ["hot"] == "Y"))
                                  .sort_values(["t", "d", "h", "title"], ascending=[False, False, False, True])["title"].head(8).tolist(),
        }

    roles = {}
    for role, codes in ROLE_SOC.items():
        g = m[m["soc"].isin(codes)]
        per = g.groupby("skills").agg(hot=("hot", lambda s: bool((s == "Y").any())),
                                      in_demand=("in_demand", lambda s: bool((s == "Y").any())))
        titles = df[df["soc"].isin(codes)].drop_duplicates("soc")[["soc", "title"]].values.tolist()
        roles[role] = {"occupations": [{"soc": c, "title": t} for c, t in titles],
                       "skills": {k: {"hot": bool(v.hot), "in_demand": bool(v.in_demand)} for k, v in per.iterrows()},
                       "examples_total": int(df[df["soc"].isin(codes)]["example"].nunique())}

    aliases = defaultdict(set)
    for ex, canon in mapping.items():
        key = ex.strip().lower()
        if len(canon) == 1 and len(key) >= 4 and key not in table:
            aliases[canon[0]].add(key)
    mapped = sum(1 for v in mapping.values() if v)
    out = {
        "dataset": f"O*NET {VERSION} Software Skills", "source_url": URL, "file": path.name, "license": "CC BY 4.0",
        "attribution": ATTRIBUTION, "rows": int(len(df)), "occupations": int(df["soc"].nunique()),
        "examples_total": len(mapping), "examples_mapped": mapped, "skills_covered": len(skills),
        "skills": skills, "roles": roles, "aliases": {k: sorted(v) for k, v in aliases.items()},
    }
    (PROCESSED_DIR / "onet_reference.json").write_text(json.dumps(out, indent=1))
    return out


def role_alignment(reference: dict, role: str, profile: list[dict]) -> dict | None:
    """Compare a market-derived role profile with the O*NET technology list for that role."""
    ref = reference.get("roles", {}).get(role)
    if not ref:
        return None
    onet = ref["skills"]
    ours = [p for p in profile if p["tier"] in ("required", "optional")
            and SKILL_BY_NAME.get(p["skill"]) and SKILL_BY_NAME[p["skill"]].kind in TOOL_KINDS]
    confirmed = [{"skill": p["skill"], "tier": p["tier"], **onet[p["skill"]]} for p in ours if p["skill"] in onet]
    market_only = [p["skill"] for p in ours if p["skill"] not in onet]
    ours_set = {p["skill"] for p in profile}
    onet_only = sorted([k for k in onet if k not in ours_set and SKILL_BY_NAME.get(k) and SKILL_BY_NAME[k].kind in TOOL_KINDS],
                       key=lambda k: (not onet[k]["hot"], k))
    return {
        "occupations": ref["occupations"], "tools_in_profile": len(ours), "confirmed": confirmed,
        "alignment": round(len(confirmed) / len(ours), 3) if ours else None,
        "market_only": market_only, "onet_only": onet_only[:15],
        "note": "Only tools, languages and platforms are compared - O*NET software lists do not cover concepts "
                "or soft skills.",
    }
