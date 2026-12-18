from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import DemandForecast, Skill
from app.schemas.common import ForecastIn
from app.services.artifacts import load_json
from app.services.queries import find_skill, forecasts, history

router = APIRouter(prefix="/api/forecast", tags=["forecast"])

CAVEAT = ("Forecasts are statistical estimates from historical posting data, shown with 80% prediction intervals. "
          "They are not certain and are limited to 12 months because the history covers ~3 years.")


def _bucket(h: int) -> str:
    return "1-3 months" if h <= 3 else ("4-6 months" if h <= 6 else "7-12 months")


def _direction(level: float, point: dict) -> str:
    if point["lower"] > level:
        return "Likely growth"
    if point["upper"] < level:
        return "Likely decline"
    change = (point["predicted"] - level) / max(level, 0.25)
    return "Leaning up" if change > 0.05 else ("Leaning down" if change < -0.05 else "Flat")


@router.post("/skills")
def forecast_skills(body: ForecastIn, db: Session = Depends(get_db)):
    metrics = load_json("forecast_metrics.json", {})
    sks = [find_skill(db, n) for n in body.skills]
    hist = history(db, [s.id for s in sks])
    fc = forecasts(db, [s.id for s in sks], body.horizon)
    out = []
    for s in sks:
        h = hist.get(s.id, [])
        f = fc.get(s.id, [])
        if not f:
            out.append({"skill": s.name, "slug": s.slug, "history": h, "forecast": [], "available": False,
                        "reason": "Too few mentions to forecast reliably (needs >= 40)."})
            continue
        level = h[-1]["rolling"] if h else 0
        end = f[-1]
        model = end["model"]
        out.append({"skill": s.name, "slug": s.slug, "category": s.category.name, "available": True, "history": h,
                    "forecast": f, "current_level": level,
                    "expected_change": round((end["predicted"] - level) / max(level, 0.25), 3),
                    "direction": _direction(level, end), "model": model,
                    "model_error": metrics.get("models", {}).get(model, {}).get(_bucket(body.horizon))})
    return {"horizon": body.horizon, "results": out, "caveat": CAVEAT, "target": metrics.get("target")}


@router.get("/history")
def forecast_history(skills: str = Query(..., description="comma-separated"), db: Session = Depends(get_db)):
    sks = [find_skill(db, n.strip()) for n in skills.split(",") if n.strip()]
    if not sks:
        raise HTTPException(422, "Provide at least one skill")
    hist = history(db, [s.id for s in sks])
    fc = forecasts(db, [s.id for s in sks])
    return {"series": [{"skill": s.name, "slug": s.slug, "history": hist.get(s.id, []), "forecast": fc.get(s.id, [])}
                       for s in sks], "caveat": CAVEAT}


@router.get("/models")
def model_report():
    """Backtest metrics for every model, selection rule and SHAP explanations."""
    m = load_json("forecast_metrics.json", {})
    e = load_json("forecast_explanations.json", {})
    return {"metrics": m, "explainability": {k: v for k, v in e.items() if k != "per_skill_h6"}, "caveat": CAVEAT}


@router.get("/outlook")
def outlook(horizon: int = Query(6, ge=1, le=12), limit: int = Query(15, ge=1, le=60), db: Session = Depends(get_db)):
    """Skills ranked by expected change at the horizon, only where the interval supports the direction."""
    rows = db.execute(select(DemandForecast, Skill).join(Skill).where(DemandForecast.horizon == horizon)).all()
    hist = history(db, [s.id for _, s in rows])
    items = []
    for f, s in rows:
        h = hist.get(s.id, [])
        level = h[-1]["rolling"] if h else 0
        p = {"predicted": f.predicted_share, "lower": f.lower, "upper": f.upper}
        items.append({"skill": s.name, "slug": s.slug, "category": s.category.name, "current": round(level, 2),
                      "predicted": round(f.predicted_share, 2), "lower": round(f.lower, 2), "upper": round(f.upper, 2),
                      "change": round((f.predicted_share - level) / max(level, 0.25), 3), "direction": _direction(level, p),
                      "trend_label": s.trend_label, "target_period": f.target_period.isoformat()})
    up = sorted([i for i in items if i["direction"] in ("Likely growth", "Leaning up")], key=lambda i: -i["change"])
    down = sorted([i for i in items if i["direction"] in ("Likely decline", "Leaning down")], key=lambda i: i["change"])
    return {"horizon": horizon, "rising": up[:limit], "falling": down[:limit], "n_forecast": len(items), "caveat": CAVEAT}
