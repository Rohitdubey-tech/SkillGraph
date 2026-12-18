from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import CareerRole, Skill
from app.routes.forecast import outlook
from app.services.artifacts import load_json

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _pct(v):
    return "n/a" if v is None else f"{v * 100:+.0f}%"


@router.get("/market")
def market_report(format: str = Query("json", pattern="^(json|md|csv)$"), db: Session = Depends(get_db)):
    rep = load_json("pipeline_report.json", {})
    fm = load_json("forecast_metrics.json", {})
    skills = db.scalars(select(Skill).where(Skill.total_mentions > 0)).all()
    top = sorted(skills, key=lambda s: -s.recent_share)[:15]
    emerging = sorted([s for s in skills if s.trend_label == "Emerging"], key=lambda s: -s.emerging_score)[:10]
    declining = sorted([s for s in skills if s.trend_label == "Declining"], key=lambda s: s.growth_rate or 0)[:10]
    roles = db.scalars(select(CareerRole).order_by(CareerRole.posting_count.desc())).all()
    out6 = outlook(horizon=6, limit=10, db=db)

    if format == "csv":
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["skill", "category", "total_mentions", "posting_share_pct", "recent_share_pct", "growth_rate",
                    "trend_label", "emerging_score", "salary_premium", "salary_n"])
        for s in sorted(skills, key=lambda s: -s.recent_share):
            w.writerow([s.name, s.category.name, s.total_mentions, round(s.posting_share, 3), round(s.recent_share, 3),
                        None if s.growth_rate is None else round(s.growth_rate, 4), s.trend_label, s.emerging_score,
                        None if s.salary_premium is None else round(s.salary_premium, 4), s.salary_n])
        return PlainTextResponse(buf.getvalue(), media_type="text/csv",
                                 headers={"Content-Disposition": "attachment; filename=skillgraph-skills.csv"})

    data = {
        "title": "SkillGraph Market Intelligence Report", "generated_at": rep.get("generated_at"),
        "provenance": {"sources": rep.get("sources"), "synthetic_postings": rep.get("synthetic_postings"),
                       "real_postings": rep.get("real_postings"), "date_range": rep.get("date_range"), "windows": rep.get("windows")},
        "summary": {"postings": rep.get("postings_analyzed"), "unique_skills": rep.get("unique_skills"),
                    "avg_skills_per_job": rep.get("avg_skills_per_job"), "emerging": len(emerging)},
        "top_skills": [{"skill": s.name, "share": round(s.recent_share, 1), "growth": s.growth_rate} for s in top],
        "emerging": [{"skill": s.name, "share": round(s.recent_share, 1), "growth": s.growth_rate, "score": s.emerging_score} for s in emerging],
        "declining": [{"skill": s.name, "share": round(s.recent_share, 1), "growth": s.growth_rate} for s in declining],
        "roles": [{"role": r.name, "postings": r.posting_count, "share": round(r.share, 1), "growth": r.growth_rate,
                   "median_salary_usd": r.median_salary_usd} for r in roles],
        "outlook_6m": {"rising": out6["rising"], "falling": out6["falling"]},
        "models": {"extraction": rep.get("extraction_eval"), "forecast_best": fm.get("best_model"),
                   "forecast_overall": rep.get("forecast", {}).get("overall"), "clustering": rep.get("clustering")},
        "caveats": [
            "Shares are % of postings mentioning a skill; they measure employer demand signals, not hiring volume.",
            "Forecasts are estimates with 80% intervals, limited to 12 months.",
            "Salary figures are associations controlling for role, seniority and country, not causal effects.",
        ] + (["This report is computed on a SYNTHETIC demo corpus; findings describe the simulation, not the real market."]
             if rep.get("synthetic_postings") else []),
    }
    if format == "json":
        return data
    L = [f"# {data['title']}", "", f"Generated {data['generated_at']} · data {rep.get('date_range')}", ""]
    if rep.get("synthetic_postings"):
        L += ["> **Synthetic demo data.** All figures come from a clearly labelled synthetic corpus.", ""]
    s = data["summary"]
    L += ["## Summary", f"- Postings analysed: **{s['postings']}**", f"- Unique skills: **{s['unique_skills']}**",
          f"- Avg skills per posting: **{s['avg_skills_per_job']}**", f"- Emerging skills: **{s['emerging']}**", "",
          "## Most in-demand skills (recent 6 months)", "| Skill | Share of postings | Growth |", "|---|---|---|"]
    L += [f"| {t['skill']} | {t['share']}% | {_pct(t['growth'])} |" for t in data["top_skills"]]
    L += ["", "## Emerging skills", "| Skill | Share | Growth | Score |", "|---|---|---|---|"]
    L += [f"| {t['skill']} | {t['share']}% | {_pct(t['growth'])} | {t['score']:.0f} |" for t in data["emerging"]]
    L += ["", "## Declining skills", "| Skill | Share | Growth |", "|---|---|---|"]
    L += [f"| {t['skill']} | {t['share']}% | {_pct(t['growth'])} |" for t in data["declining"]]
    L += ["", "## 6-month outlook (rising)", "| Skill | Now | Forecast (80% interval) | Direction |", "|---|---|---|---|"]
    L += [f"| {t['skill']} | {t['current']}% | {t['predicted']}% ({t['lower']}–{t['upper']}) | {t['direction']} |"
          for t in data["outlook_6m"]["rising"]]
    L += ["", "## Roles", "| Role | Postings | Share | Growth |", "|---|---|---|---|"]
    L += [f"| {r['role']} | {r['postings']} | {r['share']}% | {_pct(r['growth'])} |" for r in data["roles"]]
    L += ["", "## Caveats"] + [f"- {c}" for c in data["caveats"]]
    return PlainTextResponse("\n".join(L), media_type="text/markdown",
                             headers={"Content-Disposition": "attachment; filename=skillgraph-market-report.md"})
