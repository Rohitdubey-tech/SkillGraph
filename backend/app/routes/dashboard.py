from __future__ import annotations

from collections import defaultdict

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import CareerRole, JobPosting, JobSkill, PipelineRun, Skill, SkillCategory
from app.services.artifacts import load_json
from app.services.queries import history, skill_card
from ml.nlp.taxonomy import DOMAINS

router = APIRouter(prefix="/api", tags=["dashboard"])

DEFAULT_TREND = ["Python", "SQL", "Java", "React", "AWS", "Docker", "Kubernetes", "Large Language Models"]


def _pct(a, b):
    return None if not b else round(100 * (a - b) / b, 1)


@router.get("/dashboard/overview")
def overview(skills: str | None = Query(None, description="comma-separated skills for the trend chart"),
             db: Session = Depends(get_db)):
    report = load_json("pipeline_report.json", {})
    windows = report.get("windows", {})
    recent, prev = windows.get("recent", []), windows.get("previous", [])

    month = func.strftime("%Y-%m-01", JobPosting.posted_date) if db.bind.dialect.name == "sqlite" else \
        func.to_char(func.date_trunc("month", JobPosting.posted_date), "YYYY-MM-01")
    vol = dict(db.execute(select(month, func.count()).group_by(month)).all())
    vol_recent = sum(vol.get(p, 0) for p in recent)
    vol_prev = sum(vol.get(p, 0) for p in prev)

    def links_in(periods):
        q = select(func.count(JobSkill.id), func.count(func.distinct(JobSkill.skill_id))).join(JobPosting) \
            .where(month.in_(periods))
        return db.execute(q).one()
    lr, ur = links_in(recent) if recent else (0, 0)
    lp, up = links_in(prev) if prev else (0, 0)

    all_skills = db.scalars(select(Skill).where(Skill.total_mentions > 0)).all()
    emerging = sorted([s for s in all_skills if s.trend_label == "Emerging"], key=lambda s: -s.emerging_score)
    growing = [s for s in all_skills if s.trend_label in ("Emerging", "Growing")]
    fastest = max(growing, key=lambda s: s.growth_rate or 0, default=None)
    total_posts = db.scalar(select(func.count(JobPosting.id)))
    total_links = db.scalar(select(func.count(JobSkill.id)))

    kpis = [
        {"key": "postings", "label": "Job postings analyzed", "value": total_posts,
         "change": _pct(vol_recent, vol_prev), "change_label": "recent 6 mo vs prior 6 mo volume"},
        {"key": "skills", "label": "Unique skills identified", "value": len(all_skills),
         "change": _pct(ur, up), "change_label": "distinct skills seen, recent vs prior window"},
        {"key": "emerging", "label": "Emerging technologies", "value": len(emerging),
         "change": None, "change_label": "growth ≥25%, significant trend, not yet mainstream"},
        {"key": "fastest", "label": "Fastest growing skill", "value": fastest.name if fastest else "—",
         "change": round(100 * fastest.growth_rate, 1) if fastest else None, "change_label": "share growth, recent vs prior window"},
        {"key": "avg_skills", "label": "Average skills per job", "value": round(total_links / max(total_posts, 1), 2),
         "change": _pct(lr / max(vol_recent, 1), lp / max(vol_prev, 1)), "change_label": "recent vs prior window"},
    ]

    trend_names = [s.strip() for s in skills.split(",")] if skills else DEFAULT_TREND
    tsk = db.scalars(select(Skill).where(Skill.name.in_(trend_names))).all()
    hist = history(db, [s.id for s in tsk])
    order = {n: i for i, n in enumerate(trend_names)}
    trends = [{"skill": s.name, "slug": s.slug, "points": [{"period": p["period"], "share": p["share"], "rolling": p["rolling"]}
                                                          for p in hist.get(s.id, [])]}
              for s in sorted(tsk, key=lambda s: order.get(s.name, 99))]

    top = sorted(all_skills, key=lambda s: -s.recent_share)[:15]
    cats = {c.id: c for c in db.scalars(select(SkillCategory))}
    cat_counts = defaultdict(int)
    for cid, cnt in db.execute(select(Skill.category_id, func.count(JobSkill.id)).join(JobSkill).group_by(Skill.category_id)):
        cat_counts[cats[cid].name] += cnt
    roles = db.scalars(select(CareerRole).order_by(CareerRole.posting_count.desc())).all()

    radar = []
    for d in DOMAINS:
        ds = sorted([s for s in all_skills if s.category.domain == d], key=lambda s: -s.emerging_score)
        if not ds:
            continue
        top5 = ds[:5]
        w = sum(s.recent_share for s in ds) or 1
        radar.append({"domain": d, "emerging": round(sum(s.emerging_score for s in top5) / len(top5), 1),
                      "demand": round(sum(s.demand_score for s in top5) / len(top5), 1),
                      "growth": round(100 * sum((s.growth_rate or 0) * s.recent_share for s in ds) / w, 1),
                      "leaders": [s.name for s in top5[:3]]})

    salary = [{"skill": s.name, "slug": s.slug, "category": s.category.name, "share": round(s.recent_share, 2),
               "median_salary": s.median_salary_usd, "premium": s.salary_premium, "n": s.salary_n}
              for s in all_skills if s.salary_premium is not None and s.salary_n >= 60]
    run = db.scalar(select(PipelineRun).order_by(PipelineRun.id.desc()))
    return {
        "kpis": kpis,
        "demand_trends": trends,
        "top_skills": [skill_card(s) for s in top],
        "emerging": [skill_card(s) for s in emerging[:10]],
        "radar": radar,
        "role_distribution": [{"role": r.name, "count": r.posting_count, "share": round(r.share, 1),
                               "growth": r.growth_rate} for r in roles],
        "category_distribution": sorted([{"category": k, "mentions": v, "color": next(c.color for c in cats.values() if c.name == k)}
                                         for k, v in cat_counts.items()], key=lambda x: -x["mentions"]),
        "salary_vs_demand": salary,
        "monthly_volume": [{"period": k, "postings": v} for k, v in sorted(vol.items())],
        "windows": windows,
        "provenance": {"synthetic": report.get("synthetic_postings"), "real": report.get("real_postings"),
                       "sources": report.get("sources"), "generated_at": run.finished_at.isoformat() if run else None,
                       "date_range": report.get("date_range")},
    }


@router.get("/meta/pipeline")
def pipeline_meta():
    """Provenance and model-quality report of the last pipeline run."""
    return {"report": load_json("pipeline_report.json", {}),
            "forecast_metrics": load_json("forecast_metrics.json", {}),
            "keywords": load_json("keyword_discovery.json", {})}
