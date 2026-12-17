"""Career intelligence: skill normalisation, learning paths, recommendations, resume matching."""
from __future__ import annotations

import re
from functools import lru_cache

import numpy as np
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CareerRole, JobPosting, Skill, SkillRelationship
from app.services.artifacts import embedder, extractor, posting_embeddings
from ml.nlp.taxonomy import alias_table

DISCLAIMER = ("Scores measure overlap with skills that appear in job postings in this dataset. They are decision "
              "support, not a prediction of hiring outcomes; employers weigh experience, projects and interviews "
              "that a skill match cannot capture.")


@lru_cache(maxsize=1)
def _aliases() -> dict[str, str]:
    return alias_table()


def normalize_skills(names: list[str]) -> tuple[list[str], list[str]]:
    """Map free-text skill names to canonical skills; return (canonical, unknown)."""
    table = _aliases()
    canon, unknown = [], []
    for n in names:
        key = n.strip().lower()
        if not key:
            continue
        hit = table.get(key) or table.get(re.sub(r"[^a-z0-9+#. ]", "", key))
        if hit is None:
            squashed = re.sub(r"[^a-z0-9+#]", "", key)
            hit = next((v for k, v in table.items() if re.sub(r"[^a-z0-9+#]", "", k) == squashed), None)
        (canon if hit else unknown).append(hit or n.strip())
    return sorted(set(canon)), unknown


def get_role(db: Session, name: str) -> CareerRole:
    role = db.scalar(select(CareerRole).where((CareerRole.name == name) | (CareerRole.slug == name)))
    if role is None:
        raise HTTPException(404, f"Unknown role '{name}'")
    return role


def skills_by_name(db: Session, names) -> dict[str, Skill]:
    return {s.name: s for s in db.scalars(select(Skill).where(Skill.name.in_(list(names))))}


def _window_text(skill: Skill) -> str:
    w = (skill.stats or {}).get("windows", {})
    r, p = w.get("recent", []), w.get("previous", [])
    if r and p:
        return f"{p[0][:7]}–{p[-1][:7]} → {r[0][:7]}–{r[-1][:7]}"
    return "n/a"


# ------------------------------------------------------------ learning path
def learning_path(db: Session, role_name: str, current: list[str]) -> dict:
    role = get_role(db, role_name)
    have, unknown = normalize_skills(current)
    hs = set(have)
    sk = skills_by_name(db, [p["skill"] for p in role.skill_profile])
    steps = []
    for st in role.learning_path:
        s = sk.get(st["skill"])
        steps.append({**st, "have": st["skill"] in hs, "category": s.category.name if s else None,
                      "growth_rate": s.growth_rate if s else None, "trend_label": s.trend_label if s else None,
                      "recent_share": s.recent_share if s else None, "description": s.description if s else None})
    prof = [p for p in role.skill_profile if p["tier"] in ("required", "optional")]
    total = sum(p["prevalence"] for p in prof) or 1
    coverage = sum(p["prevalence"] for p in prof if p["skill"] in hs) / total
    return {
        "role": role.name, "description": role.description, "posting_count": role.posting_count,
        "median_salary_usd": role.median_salary_usd, "growth_rate": role.growth_rate,
        "required": [{**p, "have": p["skill"] in hs} for p in role.skill_profile if p["tier"] == "required"],
        "optional": [{**p, "have": p["skill"] in hs} for p in role.skill_profile if p["tier"] == "optional"],
        "learning_path": steps, "related_roles": role.related_roles, "coverage": round(100 * coverage, 1),
        "recognized_skills": have, "unrecognized_skills": unknown, "onet_reference": role.onet_reference,
        "method": "Tiers from skill prevalence in this role's postings (required >= 40%, optional 12-40%). "
                  "Order from data-driven prerequisite links (P(A|B) >= 0.55 and asymmetric) then taxonomy level.",
    }


# ------------------------------------------------------------ recommendations
def recommend(db: Session, skills: list[str], role_name: str, limit: int = 8) -> dict:
    role = get_role(db, role_name)
    have, unknown = normalize_skills(skills)
    hs = set(have)
    prof = {p["skill"]: p for p in role.skill_profile}
    sk = skills_by_name(db, list(prof) + have)
    cands = []
    for name, p in prof.items():
        if name in hs or p["tier"] == "niche" and not (sk.get(name) and sk[name].trend_label in ("Emerging", "Growing")):
            continue
        s = sk.get(name)
        if s is None:
            continue
        growth = max(-0.5, min(1.5, s.growth_rate or 0))
        prereqs = [x for x in (s.stats or {}).get("prerequisites", []) if x in prof]
        missing_pre = [x for x in prereqs if x not in hs]
        readiness = 1.0 if not missing_pre else 0.7
        tier_w = {"required": 1.3, "optional": 1.0, "niche": 0.8}[p["tier"]]
        score = (p["prevalence"] / 100) * (1 + growth) * readiness * tier_w
        cands.append((score, name, p, s, growth, missing_pre))
    cands.sort(key=lambda c: -c[0])
    recs = []
    for rank, (score, name, p, s, growth, missing_pre) in enumerate(cands[:limit]):
        pr = "High" if (p["tier"] == "required" and rank < 4) or rank < 2 else ("Medium" if rank < 6 else "Low")
        parts = [f"{p['prevalence']:.0f}% of {role.name} postings in this dataset mention {name}"
                 + (f" ({p['required_ratio'] * 100:.0f}% of those list it as required)." if p.get("required_ratio") else ".")]
        if s.growth_rate is not None:
            direction = "grew" if s.growth_rate >= 0 else "declined"
            parts.append(f"Its share of all postings {direction} {abs(s.growth_rate) * 100:.0f}% ({_window_text(s)}); "
                         f"trend: {s.trend_label}.")
        if missing_pre:
            parts.append(f"Postings that ask for {name} usually also ask for {', '.join(missing_pre)} — start there.")
        roles = [r for r in (s.stats or {}).get("roles", []) if r["prevalence"] >= 15 and r["role"] != role.name][:3]
        unlocks = [u for u in (s.stats or {}).get("unlocks", []) if u in prof and u not in hs][:3]
        recs.append({
            "skill": name, "slug": s.slug, "category": s.category.name, "priority": pr, "score": round(score, 4),
            "title": f"Learn {name}", "reason": " ".join(parts),
            "evidence": {"role_prevalence": p["prevalence"], "required_ratio": p.get("required_ratio"), "tier": p["tier"],
                         "market_share": round(s.recent_share, 2), "growth_rate": s.growth_rate, "window": _window_text(s),
                         "trend_label": s.trend_label, "emerging_score": s.emerging_score,
                         "salary_premium": s.salary_premium, "salary_premium_ci": [s.salary_premium_low, s.salary_premium_high]
                         if s.salary_premium is not None else None, "salary_n": s.salary_n},
            "related_roles": [{"role": r["role"], "prevalence": r["prevalence"]} for r in roles],
            "learning_sequence": missing_pre + [name] + unlocks,
        })
    # project recommendations: combine a top gap with the skills you already have that co-occur with it
    projects = []
    ids = {s.id: s.name for s in sk.values()}
    for r in recs[:3]:
        gap_id = sk[r["skill"]].id
        rows = db.scalars(select(SkillRelationship).where(
            (SkillRelationship.source_skill_id == gap_id) | (SkillRelationship.target_skill_id == gap_id))).all()
        partners = []
        for e in rows:
            other = e.target_skill_id if e.source_skill_id == gap_id else e.source_skill_id
            if ids.get(other) in hs:
                p_other_given_gap = e.p_target_given_source if e.source_skill_id == gap_id else e.p_source_given_target
                partners.append((p_other_given_gap, ids[other]))
        partners.sort(reverse=True)
        if partners:
            names = [n for _, n in partners[:2]]
            projects.append({
                "title": f"Build an end-to-end project combining {r['skill']} with {' and '.join(names)}",
                "reason": f"{partners[0][0] * 100:.0f}% of postings that ask for {r['skill']} also ask for {names[0]}, "
                          f"which you already have — a project that joins them demonstrates the combination employers list together.",
                "skills": [r["skill"], *names], "priority": r["priority"]})
    prof_core = [p for p in role.skill_profile if p["tier"] in ("required", "optional")]
    total = sum(p["prevalence"] for p in prof_core) or 1
    return {
        "role": role.name, "recognized_skills": have, "unrecognized_skills": unknown,
        "coverage": round(100 * sum(p["prevalence"] for p in prof_core if p["skill"] in hs) / total, 1),
        "matched": [p["skill"] for p in role.skill_profile if p["skill"] in hs],
        "recommendations": recs, "projects": projects, "disclaimer": DISCLAIMER,
        "method": "score = role prevalence × (1 + recent growth) × prerequisite readiness × tier weight",
    }


# ------------------------------------------------------------ resume matching
@lru_cache(maxsize=1)
def _role_centroids_cached(mt: float):
    from app.database.session import SessionLocal
    mat, ids, _ = posting_embeddings()
    db = SessionLocal()
    try:
        role_of = dict(db.execute(select(JobPosting.id, JobPosting.role)).all())
    finally:
        db.close()
    roles = np.array([role_of.get(int(i)) for i in ids])
    out = {}
    for r in set(roles):
        if r is None:
            continue
        V = mat[roles == r]
        c = V.mean(axis=0)
        c /= np.linalg.norm(c) + 1e-9
        sims = V @ c
        out[r] = (c, float(np.median(sims)))
    return out


def role_centroids():
    from ml.config import MODELS_DIR
    p = MODELS_DIR / "posting_embeddings.npy"
    return _role_centroids_cached(p.stat().st_mtime) if p.exists() else {}


def analyze_resume(db: Session, text: str, target_role: str | None) -> dict:
    ex = extractor().analyze_resume(text)
    have = sorted({s["skill"] for s in ex["skills"]})
    hs = set(have)
    mat, ids, backend = posting_embeddings()
    emb = embedder()
    resume_vec = None
    semantic_backend = None
    if mat is not None and emb is not None and emb.backend == backend:
        resume_vec = emb.encode([text[:4000]])[0]
        semantic_backend = backend
    cents = role_centroids() if resume_vec is not None else {}
    roles = db.scalars(select(CareerRole)).all()
    compat = []
    for r in roles:
        req = [p for p in r.skill_profile if p["tier"] == "required"]
        opt = [p for p in r.skill_profile if p["tier"] == "optional"]
        rc = sum(p["prevalence"] for p in req if p["skill"] in hs) / (sum(p["prevalence"] for p in req) or 1)
        oc = sum(p["prevalence"] for p in opt if p["skill"] in hs) / (sum(p["prevalence"] for p in opt) or 1)
        sem = None
        if r.name in cents:
            c, typical = cents[r.name]
            cos = float(resume_vec @ c)
            sem = {"cosine": round(cos, 3), "relative": round(min(1.0, max(0.0, cos / typical)), 3)}
        score = 0.6 * rc + 0.15 * oc + 0.25 * (sem["relative"] if sem else rc)
        compat.append({"role": r.name, "score": round(100 * score, 1), "required_coverage": round(100 * rc, 1),
                       "optional_coverage": round(100 * oc, 1), "semantic": sem})
    compat.sort(key=lambda c: -c["score"])
    target = target_role or (compat[0]["role"] if compat else None)
    role = get_role(db, target)
    tgt = next(c for c in compat if c["role"] == role.name)
    req = [p for p in role.skill_profile if p["tier"] == "required"]
    opt = [p for p in role.skill_profile if p["tier"] == "optional"]
    recs = recommend(db, have, role.name, limit=6)
    top_jobs = []
    if resume_vec is not None:
        sims = mat @ resume_vec
        role_ids = set(db.scalars(select(JobPosting.id).where(JobPosting.role == role.name)))
        order = [i for i in np.argsort(-sims)[:400] if int(ids[i]) in role_ids][:6]
        jobs = {j.id: j for j in db.scalars(select(JobPosting).where(JobPosting.id.in_([int(ids[i]) for i in order])))}
        for i in order:
            j = jobs[int(ids[i])]
            js = {x.skill.name for x in j.skills}
            top_jobs.append({"id": j.id, "title": j.title, "company": j.company.name, "location": j.location,
                             "similarity": round(float(sims[i]), 3), "skill_overlap": sorted(js & hs),
                             "missing": sorted(js - hs)[:8], "is_synthetic": j.is_synthetic})
    return {
        "extracted": {k: ex[k] for k in ("skill_groups", "experience_years", "projects", "education", "entities")}
                     | {"skills": [{"skill": s["skill"], "category": s["category"], "kind": s["kind"],
                                    "method": s["method"], "matched_text": s["matched_text"], "confidence": s["confidence"]}
                                   for s in ex["skills"]]},
        "target_role": role.name, "match_score": tgt["score"], "score_breakdown": tgt,
        "matching_skills": [p["skill"] for p in role.skill_profile if p["skill"] in hs],
        "missing_required": [p for p in req if p["skill"] not in hs],
        "missing_preferred": [p for p in opt if p["skill"] not in hs],
        "recommended_technologies": [{"skill": r["skill"], "priority": r["priority"], "reason": r["reason"]}
                                     for r in recs["recommendations"]],
        "role_compatibility": compat, "similar_jobs": top_jobs, "semantic_backend": semantic_backend,
        "nlp_backend": ex.get("nlp_backend"), "disclaimer": DISCLAIMER,
        "method": "score = 60% prevalence-weighted required-skill coverage + 15% optional coverage + 25% semantic "
                  "similarity of the resume to the role's posting centroid (relative to a typical posting of that role).",
    }


def extract_file_text(filename: str, data: bytes) -> str:
    import io
    name = filename.lower()
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        return "\n".join((p.extract_text() or "") for p in reader.pages)
    if name.endswith(".docx"):
        import docx
        d = docx.Document(io.BytesIO(data))
        parts = [p.text for p in d.paragraphs]
        for t in d.tables:
            for row in t.rows:
                parts.append(" | ".join(c.text for c in row.cells))
        return "\n".join(parts)
    if name.endswith(".txt") or name.endswith(".md"):
        return data.decode("utf-8", errors="ignore")
    raise HTTPException(415, "Upload a PDF, DOCX or TXT resume")
