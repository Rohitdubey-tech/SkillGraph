"""MODEL 5 - future skill demand forecasting (+ MODEL 8 explainability).

Target: monthly share of postings mentioning a skill (%).
Models: naive persistence baseline, Linear Regression (ridge), Random Forest,
XGBoost (global direct multi-horizon models on scale-free features) and a
per-skill ARIMA(1,1,0) on log share.
Evaluation: rolling-origin backtest (several forecast origins inside the
history; each model is trained only on data available at that origin) with
MAE / RMSE in percentage points and MAPE on observations with share >= 0.5%.
Uncertainty: 80% prediction intervals from empirical backtest residual
quantiles per horizon (in log space), so wider horizons get wider bands.
Explainability: exact TreeSHAP contributions from XGBoost (pred_contribs).
"""
from __future__ import annotations

import json
import pickle
import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ml.config import MAX_FORECAST_HORIZON, MODELS_DIR
from ml.feature_engineering.timeseries import EPS, FEATURES, build_rows, invert, level_at, smoothed

HORIZONS = list(range(1, MAX_FORECAST_HORIZON + 1))
BUCKETS = {"1-3 months": (1, 3), "4-6 months": (4, 6), "7-12 months": (7, 12)}


def make_models() -> dict:
    return {
        "Linear Regression": make_pipeline(StandardScaler(), Ridge(alpha=1.0)),
        "Random Forest": RandomForestRegressor(n_estimators=250, min_samples_leaf=5, max_features=0.6, n_jobs=-1,
                                               random_state=7),
        "XGBoost": xgb.XGBRegressor(n_estimators=450, max_depth=4, learning_rate=0.04, subsample=0.8,
                                    colsample_bytree=0.8, min_child_weight=5, reg_lambda=2.0, n_jobs=4,
                                    random_state=7),
    }


def arima_forecast(y: np.ndarray, t: int, steps: int) -> np.ndarray:
    from statsmodels.tsa.arima.model import ARIMA
    ly = np.log(y[: t + 1] + EPS)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            res = ARIMA(ly, order=(1, 1, 0), trend="n").fit()
            fc = res.forecast(steps)
        except Exception:  # noqa: BLE001
            fc = np.repeat(ly[-1], steps)
    return np.clip(np.exp(fc) - EPS, 0, None)


def _metrics(actual: np.ndarray, pred: np.ndarray) -> dict:
    err = pred - actual
    mask = actual >= 0.5
    return {"mae": float(np.mean(np.abs(err))), "rmse": float(np.sqrt(np.mean(err ** 2))),
            "mape": float(np.mean(np.abs(err[mask]) / actual[mask]) * 100) if mask.any() else None,
            "n": int(len(actual))}


@dataclass
class ForecastResult:
    metrics: dict
    best_model: str
    forecasts: pd.DataFrame
    explanations: dict
    intervals: dict


def run(S_df: pd.DataFrame, origins: list[int] | None = None) -> ForecastResult:
    """S_df: skills x periods share matrix (columns sorted ascending, monthly)."""
    S = S_df.values.astype(float)
    skills = list(S_df.index)
    periods = list(S_df.columns)
    months = [p.month for p in periods]
    T = S.shape[1]
    last = T - 1
    Y = np.vstack([smoothed(row) for row in S])  # forecast target: 3-month rolling share
    origins = origins or [last - 12, last - 9, last - 6]

    # ------------------------------------------------ rolling-origin backtest
    records = []
    for o in origins:
        Xtr, ytr, _ = build_rows(S, months, range(11, o), HORIZONS, max_target_idx=o)
        Xte, yte, meta = build_rows(S, months, [o], HORIZONS, max_target_idx=last)
        lv = np.array([level_at(S[s], t) for s, t, _ in meta])
        actual = np.array([Y[s, t + h] for s, t, h in meta])
        preds = {"Naive (persistence)": invert(np.zeros(len(meta)), lv)}
        for name, model in make_models().items():
            model.fit(Xtr, ytr)
            preds[name] = invert(model.predict(Xte), lv)
        ar = np.zeros(len(meta))
        cache = {}
        for i, (s, t, h) in enumerate(meta):
            if (s, t) not in cache:
                cache[(s, t)] = arima_forecast(Y[s], t, last - t)
            ar[i] = cache[(s, t)][h - 1]
        preds["ARIMA(1,1,0)"] = ar
        for name, p in preds.items():
            for i, (s, t, h) in enumerate(meta):
                records.append((name, o, h, skills[s], actual[i], p[i], lv[i]))
    bt = pd.DataFrame(records, columns=["model", "origin", "h", "skill", "actual", "pred", "level"])

    metrics: dict = {"models": {}, "origins": [str(periods[o]) for o in origins],
                     "target": "3-month trailing mean of the monthly share of postings mentioning the skill (%)",
                     "history_months": T, "max_horizon": MAX_FORECAST_HORIZON,
                     "mape_note": "MAPE computed on observations with share >= 0.5% (undefined near zero)"}
    for name, g in bt.groupby("model"):
        m = {"overall": _metrics(g.actual.values, g.pred.values)}
        for b, (lo, hi) in BUCKETS.items():
            gb = g[(g.h >= lo) & (g.h <= hi)]
            m[b] = _metrics(gb.actual.values, gb.pred.values)
        metrics["models"][name] = m
    candidates = {k: v for k, v in metrics["models"].items() if k != "Naive (persistence)"}
    best = min(candidates, key=lambda k: candidates[k]["overall"]["rmse"])
    metrics["best_model"] = best
    metrics["selection"] = "lowest overall RMSE across rolling-origin backtest"

    # residual quantiles (log space) per horizon for the chosen model -> 80% interval
    gb = bt[bt.model == best]
    res = np.log(gb.actual + EPS) - np.log(gb.pred + EPS)
    intervals = {}
    for h in HORIZONS:
        r = res[gb.h == h]
        if len(r) < 20:
            r = res[(gb.h >= h - 2) & (gb.h <= h + 2)]
        intervals[h] = (float(np.quantile(r, 0.10)), float(np.quantile(r, 0.90)))
    metrics["interval"] = "80% empirical prediction interval from backtest residuals"
    metrics["intervals_log"] = intervals

    # ------------------------------------------------ final fit + forecast
    Xall, yall, _ = build_rows(S, months, range(11, last), HORIZONS, max_target_idx=last)
    Xf, _, meta_f = build_rows(S, months, [last], HORIZONS)
    lv_f = np.array([level_at(S[s], t) for s, t, _ in meta_f])
    finals = make_models()
    for m in finals.values():
        m.fit(Xall, yall)
    if best == "ARIMA(1,1,0)":
        fc_all = {s: arima_forecast(Y[s], last, MAX_FORECAST_HORIZON) for s in range(len(skills))}
        point = np.array([fc_all[s][h - 1] for s, _, h in meta_f])
    else:
        point = invert(finals[best].predict(Xf), lv_f)
    lo = np.array([(p + EPS) * np.exp(intervals[h][0]) - EPS for p, (_, _, h) in zip(point, meta_f)]).clip(0)
    hi = np.array([(p + EPS) * np.exp(intervals[h][1]) - EPS for p, (_, _, h) in zip(point, meta_f)])
    target_periods = [(pd.Timestamp(periods[last]) + pd.DateOffset(months=h)).date() for _, _, h in meta_f]
    fc = pd.DataFrame({"skill": [skills[s] for s, _, _ in meta_f], "horizon": [h for _, _, h in meta_f],
                       "origin_period": periods[last], "target_period": target_periods,
                       "predicted_share": point, "lower": np.minimum(lo, point), "upper": np.maximum(hi, point),
                       "level": lv_f, "model_name": best})

    # ------------------------------------------------ explainability (TreeSHAP)
    booster = finals["XGBoost"].get_booster()
    contrib = booster.predict(xgb.DMatrix(Xall, feature_names=FEATURES), pred_contribs=True)
    global_imp = dict(sorted(zip(FEATURES, np.abs(contrib[:, :-1]).mean(axis=0).round(5).tolist()),
                             key=lambda kv: -kv[1]))
    cf = booster.predict(xgb.DMatrix(Xf, feature_names=FEATURES), pred_contribs=True)
    per_skill = {}
    for i, (s, _, h) in enumerate(meta_f):
        if h != 6:
            continue
        pairs = sorted(zip(FEATURES, cf[i, :-1].tolist(), Xf[i].tolist()), key=lambda kv: -abs(kv[1]))[:5]
        per_skill[skills[s]] = {"base": float(cf[i, -1]),
                                "top": [{"feature": f, "contribution": round(c, 4), "value": round(v, 4)} for f, c, v in pairs]}
    rf_imp = dict(sorted(zip(FEATURES, finals["Random Forest"].feature_importances_.round(5).tolist()),
                         key=lambda kv: -kv[1]))
    explanations = {"method": "XGBoost TreeSHAP (pred_contribs), mean |SHAP| on training rows",
                    "global": global_imp, "random_forest_impurity": rf_imp, "per_skill_h6": per_skill,
                    "feature_help": {
                        "lag1": "last month vs 3-month level", "lag12": "same month last year vs level",
                        "rm6": "6-month mean vs level", "rm12": "12-month mean vs level",
                        "slope6": "6-month log-share trend", "slope12": "12-month log-share trend",
                        "vol6": "6-month volatility", "log_level": "current demand level",
                        "seasonal_ref": "seasonal reference (t+h-12)", "horizon": "months ahead",
                        "month_sin": "target month (cyclical)", "month_cos": "target month (cyclical)",
                        "lag2": "2 months ago vs level", "lag3": "3 months ago vs level", "lag6": "6 months ago vs level"}}

    with open(MODELS_DIR / "forecast_models.pkl", "wb") as f:
        keep = {k: v for k, v in finals.items() if k in (best, "XGBoost", "Linear Regression")}
        pickle.dump({"models": keep, "features": FEATURES, "best": best}, f)
    bt.to_csv(MODELS_DIR / "forecast_backtest.csv", index=False)
    (MODELS_DIR / "forecast_metrics.json").write_text(json.dumps(metrics, indent=2, default=str))
    (MODELS_DIR / "forecast_explanations.json").write_text(json.dumps(explanations, indent=2))
    return ForecastResult(metrics, best, fc, explanations, intervals)
