"""Shared read queries used by several routes."""
from __future__ import annotations

from collections import defaultdict

import numpy as np
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import DemandForecast, Skill, SkillCategory, SkillDemandHistory


def find_skill(db: Session, key: str) -> Skill:
    s = db.scalar(select(Skill).where((Skill.slug == key.lower()) | (func.lower(Skill.name) == key.lower())))
    if s is None:
        from app.services.intelligence import normalize_skills
        canon, _ = normalize_skills([key])
        if canon:
            s = db.scalar(select(Skill).where(Skill.name == canon[0]))
    if s is None:
        raise HTTPException(404, f"Skill '{key}' not found")
    return s


def history(db: Session, skill_ids: list[int]) -> dict[int, list[dict]]:
    rows = db.execute(select(SkillDemandHistory).where(SkillDemandHistory.skill_id.in_(skill_ids))
                      .order_by(SkillDemandHistory.period)).scalars().all()
    out: dict[int, list[dict]] = defaultdict(list)
    for r in rows:
        out[r.skill_id].append({"period": r.period.isoformat(), "share": round(r.share, 3), "mentions": r.mention_count,
                                "required": r.required_count, "postings": r.posting_count})
    for sid, pts in out.items():
        shares = np.array([p["share"] for p in pts])
        roll = np.convolve(shares, np.ones(3) / 3, mode="full")[: len(shares)]
        roll[:2] = [shares[0], shares[:2].mean()]
        for p, r in zip(pts, roll):
            p["rolling"] = round(float(r), 3)
    return out


def forecasts(db: Session, skill_ids: list[int], horizon: int = 12) -> dict[int, list[dict]]:
    rows = db.execute(select(DemandForecast).where(DemandForecast.skill_id.in_(skill_ids),
                                                   DemandForecast.horizon <= horizon)
                      .order_by(DemandForecast.horizon)).scalars().all()
    out: dict[int, list[dict]] = defaultdict(list)
    for r in rows:
        out[r.skill_id].append({"period": r.target_period.isoformat(), "horizon": r.horizon,
                                "predicted": round(r.predicted_share, 3), "lower": round(r.lower, 3),
                                "upper": round(r.upper, 3), "model": r.model_name})
    return out


def skill_card(s: Skill, spark: list[float] | None = None) -> dict:
    return {"name": s.name, "slug": s.slug, "category": s.category.name, "domain": s.category.domain, "kind": s.kind,
            "level": s.level, "description": s.description, "total_mentions": s.total_mentions,
            "posting_share": round(s.posting_share, 2), "recent_share": round(s.recent_share, 2),
            "growth_rate": s.growth_rate, "trend_label": s.trend_label, "emerging_score": s.emerging_score,
            "demand_score": s.demand_score, "salary_premium": s.salary_premium, "sparkline": spark or []}


def categories(db: Session) -> list[SkillCategory]:
    return db.scalars(select(SkillCategory)).all()
