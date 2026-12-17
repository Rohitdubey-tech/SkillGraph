"""SQLAlchemy ORM models (14 domain tables + pipeline_runs for provenance)."""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (JSON, Boolean, CheckConstraint, Date, DateTime, Float, ForeignKey, Index, Integer,
                        String, Text, UniqueConstraint, func)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(),
                                                 nullable=False)


class User(TimestampMixin, Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    profile: Mapped["UserProfile"] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")
    skills: Mapped[list["UserSkill"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Company(TimestampMixin, Base):
    __tablename__ = "companies"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    industry: Mapped[str | None] = mapped_column(String(80), index=True)
    size: Mapped[str | None] = mapped_column(String(40))
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)


class SkillCategory(TimestampMixin, Base):
    __tablename__ = "skill_categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    domain: Mapped[str] = mapped_column(String(80), index=True)
    color: Mapped[str | None] = mapped_column(String(16))


class Skill(TimestampMixin, Base):
    __tablename__ = "skills"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("skill_categories.id", ondelete="RESTRICT"), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    level: Mapped[int] = mapped_column(Integer, default=2)
    description: Mapped[str | None] = mapped_column(Text)
    aliases: Mapped[list] = mapped_column(JSON, default=list)
    onet_title: Mapped[str | None] = mapped_column(String(160))
    esco_label: Mapped[str | None] = mapped_column(String(160))
    # analytics (written by the pipeline)
    total_mentions: Mapped[int] = mapped_column(Integer, default=0)
    required_mentions: Mapped[int] = mapped_column(Integer, default=0)
    posting_share: Mapped[float] = mapped_column(Float, default=0.0)          # % of all postings
    recent_share: Mapped[float] = mapped_column(Float, default=0.0)           # % in recent window
    growth_rate: Mapped[float | None] = mapped_column(Float)                  # recent vs previous window
    yoy_growth: Mapped[float | None] = mapped_column(Float)
    trend_slope: Mapped[float | None] = mapped_column(Float)                  # monthly log-share slope
    trend_pvalue: Mapped[float | None] = mapped_column(Float)
    trend_label: Mapped[str | None] = mapped_column(String(20), index=True)
    emerging_score: Mapped[float] = mapped_column(Float, default=0.0)
    demand_score: Mapped[float] = mapped_column(Float, default=0.0)
    pagerank: Mapped[float] = mapped_column(Float, default=0.0)
    degree: Mapped[int] = mapped_column(Integer, default=0)
    community: Mapped[int | None] = mapped_column(Integer)
    median_salary_usd: Mapped[float | None] = mapped_column(Float)
    salary_premium: Mapped[float | None] = mapped_column(Float)
    salary_premium_low: Mapped[float | None] = mapped_column(Float)
    salary_premium_high: Mapped[float | None] = mapped_column(Float)
    salary_n: Mapped[int] = mapped_column(Integer, default=0)
    stats: Mapped[dict] = mapped_column(JSON, default=dict)                   # role/industry breakdowns
    category: Mapped[SkillCategory] = relationship(lazy="joined")


class JobPosting(TimestampMixin, Base):
    __tablename__ = "job_postings"
    id: Mapped[int] = mapped_column(primary_key=True)
    external_id: Mapped[str] = mapped_column(String(80), unique=True)
    title: Mapped[str] = mapped_column(String(200), index=True)
    role: Mapped[str] = mapped_column(String(80), index=True)                 # normalised job family
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    location: Mapped[str] = mapped_column(String(120), index=True)
    country: Mapped[str | None] = mapped_column(String(80), index=True)
    remote: Mapped[bool] = mapped_column(Boolean, default=False)
    experience_level: Mapped[str | None] = mapped_column(String(20), index=True)
    min_years: Mapped[int | None] = mapped_column(Integer)
    industry: Mapped[str | None] = mapped_column(String(80), index=True)
    salary_min: Mapped[float | None] = mapped_column(Float)
    salary_max: Mapped[float | None] = mapped_column(Float)
    salary_currency: Mapped[str | None] = mapped_column(String(8))
    salary_usd_annual: Mapped[float | None] = mapped_column(Float)
    posted_date: Mapped[date] = mapped_column(Date, index=True)
    source: Mapped[str] = mapped_column(String(80), index=True)
    source_url: Mapped[str | None] = mapped_column(String(500))
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    raw_description: Mapped[str] = mapped_column(Text)
    clean_description: Mapped[str] = mapped_column(Text)
    analysis: Mapped[dict] = mapped_column(JSON, default=dict)
    cluster_id: Mapped[int | None] = mapped_column(Integer, index=True)
    company: Mapped[Company] = relationship(lazy="joined")
    skills: Mapped[list["JobSkill"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    __table_args__ = (Index("ix_job_role_date", "role", "posted_date"),)


class JobSkill(Base):
    __tablename__ = "job_skills"
    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("job_postings.id", ondelete="CASCADE"), index=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), index=True)
    requirement_type: Mapped[str] = mapped_column(String(12))  # required | preferred
    matched_text: Mapped[str | None] = mapped_column(String(120))
    method: Mapped[str] = mapped_column(String(24))
    confidence: Mapped[float] = mapped_column(Float)
    job: Mapped[JobPosting] = relationship(back_populates="skills")
    skill: Mapped[Skill] = relationship(lazy="joined")
    __table_args__ = (UniqueConstraint("job_id", "skill_id", name="uq_job_skill"),
                      CheckConstraint("requirement_type in ('required','preferred')", name="ck_req_type"))


class SkillRelationship(Base):
    __tablename__ = "skill_relationships"
    id: Mapped[int] = mapped_column(primary_key=True)
    source_skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), index=True)
    target_skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), index=True)
    cooccurrence_count: Mapped[int] = mapped_column(Integer)
    jaccard: Mapped[float] = mapped_column(Float)
    npmi: Mapped[float] = mapped_column(Float)
    lift: Mapped[float] = mapped_column(Float)
    p_target_given_source: Mapped[float] = mapped_column(Float)
    p_source_given_target: Mapped[float] = mapped_column(Float)
    weight: Mapped[float] = mapped_column(Float)
    __table_args__ = (UniqueConstraint("source_skill_id", "target_skill_id", name="uq_skill_pair"),
                      CheckConstraint("source_skill_id < target_skill_id", name="ck_pair_order"))


class SkillDemandHistory(Base):
    __tablename__ = "skill_demand_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), index=True)
    period: Mapped[date] = mapped_column(Date, index=True)  # first day of month
    mention_count: Mapped[int] = mapped_column(Integer)
    required_count: Mapped[int] = mapped_column(Integer)
    posting_count: Mapped[int] = mapped_column(Integer)     # all postings that month (denominator)
    share: Mapped[float] = mapped_column(Float)             # % of postings mentioning the skill
    __table_args__ = (UniqueConstraint("skill_id", "period", name="uq_skill_period"),)


class DemandForecast(Base):
    __tablename__ = "demand_forecasts"
    id: Mapped[int] = mapped_column(primary_key=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), index=True)
    model_name: Mapped[str] = mapped_column(String(40))
    origin_period: Mapped[date] = mapped_column(Date)
    target_period: Mapped[date] = mapped_column(Date, index=True)
    horizon: Mapped[int] = mapped_column(Integer)
    predicted_share: Mapped[float] = mapped_column(Float)
    lower: Mapped[float] = mapped_column(Float)
    upper: Mapped[float] = mapped_column(Float)
    generated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    __table_args__ = (UniqueConstraint("skill_id", "model_name", "origin_period", "target_period",
                                       name="uq_forecast"),)


class CareerRole(TimestampMixin, Base):
    __tablename__ = "career_roles"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    posting_count: Mapped[int] = mapped_column(Integer, default=0)
    share: Mapped[float] = mapped_column(Float, default=0.0)
    growth_rate: Mapped[float | None] = mapped_column(Float)
    median_salary_usd: Mapped[float | None] = mapped_column(Float)
    skill_profile: Mapped[list] = mapped_column(JSON, default=list)   # [{skill, prevalence, required_ratio, tier}]
    learning_path: Mapped[list] = mapped_column(JSON, default=list)
    related_roles: Mapped[list] = mapped_column(JSON, default=list)
    cluster_ids: Mapped[list] = mapped_column(JSON, default=list)
    onet_reference: Mapped[dict | None] = mapped_column(JSON)  # alignment with O*NET occupation tech lists


class UserProfile(TimestampMixin, Base):
    __tablename__ = "user_profiles"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    headline: Mapped[str | None] = mapped_column(String(200))
    location: Mapped[str | None] = mapped_column(String(120))
    experience_years: Mapped[float | None] = mapped_column(Float)
    target_role_id: Mapped[int | None] = mapped_column(ForeignKey("career_roles.id", ondelete="SET NULL"))
    user: Mapped[User] = relationship(back_populates="profile")
    target_role: Mapped[CareerRole | None] = relationship(lazy="joined")


class UserSkill(TimestampMixin, Base):
    __tablename__ = "user_skills"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"))
    proficiency: Mapped[int] = mapped_column(Integer, default=3)  # 1-5
    source: Mapped[str] = mapped_column(String(20), default="manual")
    user: Mapped[User] = relationship(back_populates="skills")
    skill: Mapped[Skill] = relationship(lazy="joined")
    __table_args__ = (UniqueConstraint("user_id", "skill_id", name="uq_user_skill"),)


class ResumeAnalysis(Base):
    __tablename__ = "resume_analyses"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    filename: Mapped[str] = mapped_column(String(255))
    target_role_id: Mapped[int | None] = mapped_column(ForeignKey("career_roles.id", ondelete="SET NULL"))
    extracted: Mapped[dict] = mapped_column(JSON)
    result: Mapped[dict] = mapped_column(JSON)
    match_score: Mapped[float | None] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Recommendation(Base):
    __tablename__ = "recommendations"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    target_role_id: Mapped[int | None] = mapped_column(ForeignKey("career_roles.id", ondelete="SET NULL"))
    skill_id: Mapped[int | None] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(20))      # skill | project
    priority: Mapped[str] = mapped_column(String(10))  # High | Medium | Low
    score: Mapped[float] = mapped_column(Float)
    title: Mapped[str] = mapped_column(String(200))
    reason: Mapped[str] = mapped_column(Text)
    evidence: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)
    sources: Mapped[dict] = mapped_column(JSON)
    stats: Mapped[dict] = mapped_column(JSON)
