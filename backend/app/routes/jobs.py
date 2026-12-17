from __future__ import annotations

import math
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import Company, JobPosting, JobSkill, Skill
from app.schemas.common import AnalyzeIn, JobCard, JobDetail, Page
from app.services.artifacts import extractor
from app.services.queries import find_skill

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


def _card(j: JobPosting) -> dict:
    a = j.analysis or {}
    return {"id": j.id, "title": j.title, "role": j.role, "company": j.company.name, "industry": j.industry,
            "location": j.location, "country": j.country, "remote": j.remote, "experience_level": j.experience_level,
            "min_years": j.min_years, "salary_min": j.salary_min, "salary_max": j.salary_max,
            "salary_currency": j.salary_currency, "salary_usd_annual": j.salary_usd_annual, "posted_date": j.posted_date,
            "source": j.source, "source_url": j.source_url, "is_synthetic": j.is_synthetic,
            "required_skills": a.get("required_skills", []), "preferred_skills": a.get("preferred_skills", [])}


@router.get("", response_model=Page[JobCard])
def list_jobs(q: str | None = None, location: str | None = None, experience_level: str | None = None,
              industry: str | None = None, company: str | None = None, role: str | None = None,
              date_from: date | None = None, date_to: date | None = None,
              skills: str | None = Query(None, description="comma-separated; postings must mention all"),
              remote: bool | None = None, salary_only: bool = False,
              sort: str = Query("newest", pattern="^(newest|oldest|salary)$"),
              page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=50), db: Session = Depends(get_db)):
    stmt = select(JobPosting).join(Company)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(func.lower(JobPosting.title).like(like), func.lower(Company.name).like(like)))
    if location:
        stmt = stmt.where(JobPosting.location == location)
    if experience_level:
        stmt = stmt.where(JobPosting.experience_level == experience_level)
    if industry:
        stmt = stmt.where(JobPosting.industry == industry)
    if company:
        stmt = stmt.where(Company.name == company)
    if role:
        stmt = stmt.where(JobPosting.role == role)
    if date_from:
        stmt = stmt.where(JobPosting.posted_date >= date_from)
    if date_to:
        stmt = stmt.where(JobPosting.posted_date <= date_to)
    if remote is not None:
        stmt = stmt.where(JobPosting.remote == remote)
    if salary_only:
        stmt = stmt.where(JobPosting.salary_usd_annual.is_not(None))
    if skills:
        for name in [s.strip() for s in skills.split(",") if s.strip()]:
            sk = find_skill(db, name)
            stmt = stmt.where(JobPosting.id.in_(select(JobSkill.job_id).where(JobSkill.skill_id == sk.id)))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    order = {"newest": JobPosting.posted_date.desc(), "oldest": JobPosting.posted_date.asc(),
             "salary": JobPosting.salary_usd_annual.desc().nulls_last()}[sort]
    rows = db.scalars(stmt.order_by(order, JobPosting.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": [_card(j) for j in rows], "total": total, "page": page, "page_size": page_size,
            "pages": math.ceil(total / page_size) if total else 0}


@router.get("/filters")
def filters(db: Session = Depends(get_db)):
    def distinct(col):
        return [r for r in db.scalars(select(col).distinct().order_by(col)) if r]
    rng = db.execute(select(func.min(JobPosting.posted_date), func.max(JobPosting.posted_date))).one()
    top_companies = db.execute(select(Company.name, func.count(JobPosting.id)).join(JobPosting)
                               .group_by(Company.name).order_by(func.count(JobPosting.id).desc()).limit(40)).all()
    return {"locations": distinct(JobPosting.location), "experience_levels": ["Entry", "Mid", "Senior", "Lead"],
            "industries": distinct(JobPosting.industry), "roles": distinct(JobPosting.role),
            "companies": [c for c, _ in top_companies], "date_min": rng[0], "date_max": rng[1]}


@router.get("/{job_id}", response_model=JobDetail)
def get_job(job_id: int, db: Session = Depends(get_db)):
    j = db.get(JobPosting, job_id)
    if j is None:
        raise HTTPException(404, "Job posting not found")
    sk = [{"name": x.skill.name, "slug": x.skill.slug, "category": x.skill.category.name, "requirement": x.requirement_type,
           "matched_text": x.matched_text, "method": x.method, "confidence": x.confidence} for x in j.skills]
    return {**_card(j), "description": j.clean_description, "skills": sorted(sk, key=lambda s: (s["requirement"], s["name"])),
            "analysis": j.analysis or {}, "cluster_id": j.cluster_id}


@router.post("/analyze")
def analyze(body: AnalyzeIn, db: Session = Depends(get_db)):
    """Run the NLP pipeline on any job description text."""
    res = extractor().analyze(body.text)
    names = {s["skill"] for s in res["skills"]}
    meta = {s.name: s for s in db.scalars(select(Skill).where(Skill.name.in_(names)))}
    for s in res["skills"]:
        m = meta.get(s["skill"])
        if m:
            s.update(slug=m.slug, recent_share=round(m.recent_share, 2), growth_rate=m.growth_rate, trend_label=m.trend_label)
    return res
