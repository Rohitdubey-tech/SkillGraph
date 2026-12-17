from __future__ import annotations

import math

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import JobPosting, JobSkill, Skill, SkillCategory, SkillRelationship
from app.services.artifacts import load_json
from app.services.queries import find_skill, forecasts, history, skill_card

router = APIRouter(prefix="/api/skills", tags=["skills"])
ONET_ATTRIBUTION = ("O*NET 31.1 Database, USDOL/ETA, CC BY 4.0. Modified by SkillGraph; not endorsed by USDOL/ETA.")

SORTS = {"demand": Skill.recent_share.desc(), "mentions": Skill.total_mentions.desc(),
         "growth": Skill.growth_rate.desc().nulls_last(), "emerging": Skill.emerging_score.desc(),
         "name": Skill.name.asc(), "salary": Skill.salary_premium.desc().nulls_last()}


@router.get("")
def list_skills(q: str | None = None, category: str | None = None, domain: str | None = None,
                trend: str | None = None, sort: str = Query("demand", pattern="^(demand|mentions|growth|emerging|name|salary)$"),
                include_unseen: bool = False, page: int = Query(1, ge=1), page_size: int = Query(40, ge=1, le=200),
                db: Session = Depends(get_db)):
    stmt = select(Skill).join(SkillCategory)
    if not include_unseen:
        stmt = stmt.where(Skill.total_mentions > 0)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(func.lower(Skill.name).like(like), func.lower(Skill.description).like(like)))
    if category:
        stmt = stmt.where(SkillCategory.name == category)
    if domain:
        stmt = stmt.where(SkillCategory.domain == domain)
    if trend:
        stmt = stmt.where(Skill.trend_label == trend)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(SORTS[sort], Skill.name).offset((page - 1) * page_size).limit(page_size)).all()
    hist = history(db, [s.id for s in rows])
    items = [skill_card(s, [p["rolling"] for p in hist.get(s.id, [])]) for s in rows]
    return {"items": items, "total": total, "page": page, "page_size": page_size,
            "pages": math.ceil(total / page_size) if total else 0}


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    rows = db.execute(select(SkillCategory, func.count(Skill.id)).join(Skill)
                      .where(Skill.total_mentions > 0).group_by(SkillCategory.id)).all()
    return [{"name": c.name, "domain": c.domain, "color": c.color, "skills": n} for c, n in rows]


@router.get("/trending")
def trending(limit: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    """Emerging + growing + declining skills with the evidence behind each label."""
    report = load_json("pipeline_report.json", {})
    skills = db.scalars(select(Skill).where(Skill.total_mentions > 0)).all()
    hist = history(db, [s.id for s in skills])

    def row(s):
        st = s.stats or {}
        return {**skill_card(s, [p["rolling"] for p in hist.get(s.id, [])]), "yoy_growth": s.yoy_growth,
                "trend_pvalue": s.trend_pvalue, "monthly_growth_pct": st.get("monthly_growth_pct"),
                "previous_share": st.get("previous_share"), "recent_mentions": st.get("recent_mentions"),
                "role_breadth": st.get("role_breadth"), "role_breadth_prev": st.get("role_breadth_prev"),
                "industries": st.get("industry_count")}
    by = lambda lab: [s for s in skills if s.trend_label == lab]  # noqa: E731
    return {
        "windows": report.get("windows"),
        "method": {
            "growth": "mean monthly share in the recent 6 complete months vs the 6 months before",
            "trend": "OLS slope of log share over the last 12 months (p-value from the t-test on the slope)",
            "emerging": "growth >= 25%, slope > 0 with p < 0.05, and share < 10% in the previous window "
                        "(popular skills are not 'emerging' just because they are common)",
            "growing": "growth >= 10% with slope > 0 (p < 0.10)", "declining": "growth <= -10% with slope < 0 (p < 0.10), or year-over-year <= -25% with a significant "
                         "(p < 0.01) downward trend across the full history",
            "min_support": "at least 20 mentions in the recent or previous window (20 in the recent window for Emerging)",
        },
        "emerging": [row(s) for s in sorted(by("Emerging"), key=lambda s: -s.emerging_score)[:limit]],
        "growing": [row(s) for s in sorted(by("Growing"), key=lambda s: -(s.growth_rate or 0))[:limit]],
        "declining": [row(s) for s in sorted(by("Declining"), key=lambda s: s.growth_rate or 0)[:limit]],
        "core": [row(s) for s in sorted(by("Core"), key=lambda s: -s.recent_share)[:limit]],
        "counts": {lab: len(by(lab)) for lab in ("Emerging", "Growing", "Stable", "Core", "Declining", "Insufficient data")},
    }


@router.get("/network")
def network(min_mentions: int = Query(25, ge=1), min_npmi: float = Query(0.12, ge=-1, le=1),
            category: str | None = None, max_nodes: int = Query(110, ge=10, le=250),
            top_k: int = Query(5, ge=1, le=50, description="keep each skill's k strongest links (backbone)"),
            db: Session = Depends(get_db)):
    """Skill co-occurrence graph. Edges come only from co-mentions in job descriptions."""
    stmt = select(Skill).join(SkillCategory).where(Skill.total_mentions >= min_mentions)
    if category:
        stmt = stmt.where(SkillCategory.name == category)
    nodes = db.scalars(stmt.order_by(Skill.total_mentions.desc()).limit(max_nodes)).all()
    ids = {s.id: s for s in nodes}
    edges = db.scalars(select(SkillRelationship).where(SkillRelationship.source_skill_id.in_(ids),
                                                       SkillRelationship.target_skill_id.in_(ids),
                                                       SkillRelationship.npmi >= min_npmi)).all()
    # backbone: an edge survives if it is among the top_k strongest for either endpoint
    by_node: dict[int, list] = {}
    for e in edges:
        by_node.setdefault(e.source_skill_id, []).append(e)
        by_node.setdefault(e.target_skill_id, []).append(e)
    keep = set()
    for lst in by_node.values():
        for e in sorted(lst, key=lambda x: -x.weight)[:top_k]:
            keep.add(e.id)
    edges = [e for e in edges if e.id in keep]
    return {
        "nodes": [{"id": s.slug, "name": s.name, "category": s.category.name, "domain": s.category.domain,
                   "color": s.category.color, "mentions": s.total_mentions, "share": round(s.recent_share, 2),
                   "growth": s.growth_rate, "trend": s.trend_label, "pagerank": s.pagerank, "degree": s.degree,
                   "community": s.community, "level": s.level,
                   "roles": [r["role"] for r in (s.stats or {}).get("roles", [])[:3]]} for s in nodes],
        "links": [{"source": ids[e.source_skill_id].slug, "target": ids[e.target_skill_id].slug, "count": e.cooccurrence_count,
                   "npmi": round(e.npmi, 3), "jaccard": round(e.jaccard, 3), "lift": round(e.lift, 2),
                   "weight": round(e.weight, 3)} for e in edges],
        "method": "Edges: co-mention in the same posting (count >= 12, NPMI >= threshold); the view keeps each "
                  "skill's strongest links (backbone). Node size: mentions. Regions: greedy-modularity communities.",
    }


@router.get("/{name}")
def skill_detail(name: str, db: Session = Depends(get_db)):
    s = find_skill(db, name)
    st = s.stats or {}
    rels = db.scalars(select(SkillRelationship).where(or_(SkillRelationship.source_skill_id == s.id,
                                                          SkillRelationship.target_skill_id == s.id))).all()
    other_ids = [e.target_skill_id if e.source_skill_id == s.id else e.source_skill_id for e in rels]
    others = {o.id: o for o in db.scalars(select(Skill).where(Skill.id.in_(other_ids)))}
    related = []
    for e in rels:
        mine_is_source = e.source_skill_id == s.id
        o = others[e.target_skill_id if mine_is_source else e.source_skill_id]
        related.append({"name": o.name, "slug": o.slug, "category": o.category.name, "count": e.cooccurrence_count,
                        "npmi": round(e.npmi, 3), "lift": round(e.lift, 2),
                        "p_other_given_this": round(e.p_target_given_source if mine_is_source else e.p_source_given_target, 3),
                        "p_this_given_other": round(e.p_source_given_target if mine_is_source else e.p_target_given_source, 3),
                        "trend": o.trend_label})
    related.sort(key=lambda r: -r["npmi"] * math.log1p(r["count"]))
    expl = (load_json("forecast_explanations.json", {}) or {}).get("per_skill_h6", {}).get(s.name)
    recent_jobs = db.scalars(select(JobPosting).join(JobSkill).where(JobSkill.skill_id == s.id)
                             .order_by(JobPosting.posted_date.desc()).limit(5)).all()
    prereq, unlocks = st.get("prerequisites", []), st.get("unlocks", [])
    return {
        **skill_card(s), "aliases": s.aliases, "onet_title": s.onet_title, "esco_label": s.esco_label,
        "required_mentions": s.required_mentions, "yoy_growth": s.yoy_growth, "trend_slope": s.trend_slope,
        "trend_pvalue": s.trend_pvalue, "pagerank": s.pagerank, "degree": s.degree, "community": s.community,
        "salary": None if s.salary_premium is None else {
            "premium": s.salary_premium, "low": s.salary_premium_low, "high": s.salary_premium_high,
            "median_with_skill": s.median_salary_usd, "n": s.salary_n,
            "note": "Association controlling for role, seniority and country (ridge regression on log salary, "
                    "bootstrap 95% CI). Not a causal effect."},
        "onet": None if not st.get("onet") else {**st["onet"], "attribution": ONET_ATTRIBUTION},
        "stats": st, "history": history(db, [s.id]).get(s.id, []), "forecast": forecasts(db, [s.id]).get(s.id, []),
        "related": related[:16], "explanation": expl,
        "learning_sequence": {"before": prereq, "skill": s.name, "after": unlocks},
        "recent_jobs": [{"id": j.id, "title": j.title, "company": j.company.name, "location": j.location,
                         "posted_date": j.posted_date.isoformat(), "is_synthetic": j.is_synthetic} for j in recent_jobs],
    }
