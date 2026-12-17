from __future__ import annotations

from datetime import date
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, EmailStr, Field

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


class ErrorOut(BaseModel):
    detail: str


# ------------------------------------------------------------------ auth
class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str


class TokenOut(BaseModel):
    token: str
    user: UserOut


class ProfileIn(BaseModel):
    headline: str | None = None
    location: str | None = None
    experience_years: float | None = Field(default=None, ge=0, le=60)
    target_role: str | None = None
    skills: list[str] | None = None


# ------------------------------------------------------------------ jobs
class JobSkillOut(BaseModel):
    name: str
    slug: str
    category: str
    requirement: str
    matched_text: str | None = None
    method: str
    confidence: float


class JobCard(BaseModel):
    id: int
    title: str
    role: str
    company: str
    industry: str | None
    location: str
    country: str | None
    remote: bool
    experience_level: str | None
    min_years: int | None
    salary_min: float | None
    salary_max: float | None
    salary_currency: str | None
    salary_usd_annual: float | None
    posted_date: date
    source: str
    source_url: str | None
    is_synthetic: bool
    required_skills: list[str]
    preferred_skills: list[str]


class JobDetail(JobCard):
    description: str
    skills: list[JobSkillOut]
    analysis: dict[str, Any]
    cluster_id: int | None


class AnalyzeIn(BaseModel):
    text: str = Field(min_length=30, max_length=60000)


# ------------------------------------------------------------------ skills
class SkillCard(BaseModel):
    name: str
    slug: str
    category: str
    domain: str
    kind: str
    level: int
    description: str | None
    total_mentions: int
    posting_share: float
    recent_share: float
    growth_rate: float | None
    trend_label: str | None
    emerging_score: float
    demand_score: float
    salary_premium: float | None
    sparkline: list[float] = []


class ForecastIn(BaseModel):
    skills: list[str] = Field(min_length=1, max_length=8)
    horizon: int = Field(default=6, ge=1, le=12)


class LearningPathIn(BaseModel):
    target_role: str
    current_skills: list[str] = []


class RecommendIn(BaseModel):
    skills: list[str] = Field(default_factory=list, max_length=80)
    target_role: str
    experience_years: float | None = None
    save: bool = False


class ResumeAnalyzeIn(BaseModel):
    text: str = Field(min_length=50, max_length=80000)
    target_role: str | None = None
    filename: str | None = "pasted-text"
