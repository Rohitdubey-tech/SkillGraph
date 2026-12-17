from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import CareerRole, Skill, User, UserProfile, UserSkill
from app.schemas.common import LoginIn, ProfileIn, RegisterIn, TokenOut, UserOut
from app.services.auth import current_user, hash_password, make_token, verify_password
from app.services.intelligence import normalize_skills

router = APIRouter(prefix="/api/auth", tags=["auth"])
profile_router = APIRouter(prefix="/api/profile", tags=["profile"])

DEMO_EMAIL = "demo@skillgraph.local"


@router.post("/register", response_model=TokenOut, status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == body.email.lower())):
        raise HTTPException(409, "An account with this email already exists")
    u = User(email=body.email.lower(), name=body.name.strip(), password_hash=hash_password(body.password))
    db.add(u); db.flush()
    db.add(UserProfile(user_id=u.id))
    db.commit()
    return {"token": make_token(u.id), "user": UserOut.model_validate(u)}


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == body.email.lower()))
    if not u or not verify_password(body.password, u.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return {"token": make_token(u.id), "user": UserOut.model_validate(u)}


@router.post("/demo", response_model=TokenOut)
def demo(db: Session = Depends(get_db)):
    """Passwordless demo workspace (random unusable password) with a sample profile."""
    u = db.scalar(select(User).where(User.email == DEMO_EMAIL))
    if u is None:
        u = User(email=DEMO_EMAIL, name="Demo Analyst", password_hash=hash_password(secrets.token_urlsafe(32)))
        db.add(u); db.flush()
        role = db.scalar(select(CareerRole).where(CareerRole.name == "Data Scientist"))
        db.add(UserProfile(user_id=u.id, headline="Aspiring data scientist", experience_years=1.5,
                           target_role_id=role.id if role else None))
        for name in ("Python", "SQL", "Pandas", "Excel"):
            s = db.scalar(select(Skill).where(Skill.name == name))
            if s:
                db.add(UserSkill(user_id=u.id, skill_id=s.id, source="manual"))
        db.commit()
    return {"token": make_token(u.id), "user": UserOut.model_validate(u)}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user


def _profile_out(user: User, db: Session) -> dict:
    p = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    skills = db.scalars(select(UserSkill).where(UserSkill.user_id == user.id)).all()
    return {"user": {"id": user.id, "name": user.name, "email": user.email},
            "headline": p.headline if p else None, "location": p.location if p else None,
            "experience_years": p.experience_years if p else None,
            "target_role": p.target_role.name if p and p.target_role else None,
            "skills": sorted(s.skill.name for s in skills)}


@profile_router.get("")
def get_profile(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _profile_out(user, db)


@profile_router.put("")
def put_profile(body: ProfileIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    if p is None:
        p = UserProfile(user_id=user.id); db.add(p)
    for f in ("headline", "location", "experience_years"):
        v = getattr(body, f)
        if v is not None:
            setattr(p, f, v)
    if body.target_role is not None:
        role = db.scalar(select(CareerRole).where(CareerRole.name == body.target_role))
        if role is None:
            raise HTTPException(404, f"Unknown role '{body.target_role}'")
        p.target_role = role
    if body.skills is not None:
        canon, _ = normalize_skills(body.skills)
        db.execute(delete(UserSkill).where(UserSkill.user_id == user.id))
        for s in db.scalars(select(Skill).where(Skill.name.in_(canon))):
            db.add(UserSkill(user_id=user.id, skill_id=s.id, source="manual"))
    db.commit()
    db.refresh(p)
    return _profile_out(user, db)
