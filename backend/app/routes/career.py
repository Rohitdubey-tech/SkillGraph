from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import CareerRole, Recommendation, ResumeAnalysis, Skill, User
from app.schemas.common import LearningPathIn, RecommendIn, ResumeAnalyzeIn
from app.services.artifacts import load_json
from app.services.auth import optional_user
from app.services.intelligence import analyze_resume, extract_file_text, get_role, learning_path, recommend

router = APIRouter(prefix="/api", tags=["career"])

MAX_UPLOAD = 5 * 1024 * 1024


@router.get("/career/roles")
def roles(db: Session = Depends(get_db)):
    out = []
    for r in db.scalars(select(CareerRole).order_by(CareerRole.posting_count.desc())):
        out.append({"name": r.name, "slug": r.slug, "description": r.description, "posting_count": r.posting_count,
                    "share": round(r.share, 1), "growth_rate": r.growth_rate, "median_salary_usd": r.median_salary_usd,
                    "top_skills": [p["skill"] for p in r.skill_profile[:6]], "related_roles": r.related_roles})
    return out


@router.get("/career/roles/{name}")
def role_detail(name: str, db: Session = Depends(get_db)):
    r = get_role(db, name)
    return {"name": r.name, "description": r.description, "posting_count": r.posting_count, "share": r.share,
            "growth_rate": r.growth_rate, "median_salary_usd": r.median_salary_usd, "skill_profile": r.skill_profile,
            "learning_path": r.learning_path, "related_roles": r.related_roles, "cluster_ids": r.cluster_ids,
            "onet_reference": r.onet_reference}


@router.get("/career/clusters")
def clusters():
    c = load_json("clusters.json")
    if c is None:
        raise HTTPException(404, "Clustering has not been run")
    return c


@router.post("/career/learning-path")
def learning(body: LearningPathIn, db: Session = Depends(get_db)):
    return learning_path(db, body.target_role, body.current_skills)


@router.post("/recommendations/generate")
def generate(body: RecommendIn, db: Session = Depends(get_db), user: User | None = Depends(optional_user)):
    res = recommend(db, body.skills, body.target_role)
    if body.save and user is not None:
        role = get_role(db, body.target_role)
        ids = {s.name: s.id for s in db.scalars(select(Skill).where(Skill.name.in_([r["skill"] for r in res["recommendations"]])))}
        for r in res["recommendations"]:
            db.add(Recommendation(user_id=user.id, target_role_id=role.id, skill_id=ids.get(r["skill"]), kind="skill",
                                  priority=r["priority"], score=r["score"], title=r["title"], reason=r["reason"],
                                  evidence=r["evidence"]))
        for p in res["projects"]:
            db.add(Recommendation(user_id=user.id, target_role_id=role.id, kind="project", priority=p["priority"],
                                  score=0, title=p["title"], reason=p["reason"], evidence={"skills": p["skills"]}))
        db.commit()
        res["saved"] = True
    return res


def _store(db: Session, user: User | None, filename: str, result: dict) -> dict:
    role = db.scalar(select(CareerRole).where(CareerRole.name == result["target_role"]))
    ra = ResumeAnalysis(user_id=user.id if user else None, filename=filename[:255], target_role_id=role.id if role else None,
                        extracted=result["extracted"], result={k: v for k, v in result.items() if k != "extracted"},
                        match_score=result["match_score"])
    db.add(ra); db.commit()
    result["analysis_id"] = ra.id
    return result


@router.post("/resume/upload")
async def upload_resume(file: UploadFile = File(...), target_role: str | None = Form(None),
                        db: Session = Depends(get_db), user: User | None = Depends(optional_user)):
    data = await file.read()
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "Resume must be under 5 MB")
    text = extract_file_text(file.filename or "resume", data)
    if len(text.strip()) < 50:
        raise HTTPException(422, "Could not read text from this file (scanned PDFs need OCR first)")
    res = analyze_resume(db, text, target_role or None)
    res["text_preview"] = text[:1200]
    return _store(db, user, file.filename or "resume", res)


@router.post("/resume/analyze")
def analyze_text(body: ResumeAnalyzeIn, db: Session = Depends(get_db), user: User | None = Depends(optional_user)):
    return _store(db, user, body.filename or "pasted-text", analyze_resume(db, body.text, body.target_role))
