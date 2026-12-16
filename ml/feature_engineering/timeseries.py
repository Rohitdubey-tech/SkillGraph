"""Time-series features for skill demand forecasting.

All features are scale-free (log-ratios against the 3-month rolling level), so
one global model can learn from every skill's history at once.
"""
from __future__ import annotations

import numpy as np

EPS = 0.05  # in share percentage points; stabilises logs for rare skills
MIN_HISTORY = 12

FEATURES = ["lag1", "lag2", "lag3", "lag6", "lag12", "rm6", "rm12", "slope6", "slope12", "vol6",
            "log_level", "seasonal_ref", "horizon", "month_sin", "month_cos"]


def _slope(y: np.ndarray) -> float:
    x = np.arange(len(y), dtype=float)
    x -= x.mean()
    return float((x * (y - y.mean())).sum() / (x ** 2).sum())


def features_at(y: np.ndarray, t: int, h: int, target_month: int) -> list[float]:
    """Features for origin index t (inclusive) and horizon h, from history y[:t+1] only."""
    ly = np.log(y[: t + 1] + EPS)
    level = np.log(y[t - 2: t + 1].mean() + EPS)
    rel = lambda k: ly[t - k + 1] - level  # noqa: E731  lag k relative to level
    seas_idx = t + h - 12
    return [
        rel(1), rel(2), rel(3), rel(6), rel(12),
        np.log(y[t - 5: t + 1].mean() + EPS) - level,
        np.log(y[t - 11: t + 1].mean() + EPS) - level,
        _slope(ly[t - 5: t + 1]), _slope(ly[t - 11: t + 1]),
        float(np.std(ly[t - 5: t + 1])),
        level,
        ly[seas_idx] - level if 0 <= seas_idx <= t else 0.0,
        float(h),
        np.sin(2 * np.pi * target_month / 12), np.cos(2 * np.pi * target_month / 12),
    ]


def level_at(y: np.ndarray, t: int) -> float:
    return float(y[t - 2: t + 1].mean())


def smoothed(y: np.ndarray) -> np.ndarray:
    """Trailing 3-month mean share: the demand *level* we forecast (monthly values carry sampling noise)."""
    out = np.convolve(y, np.ones(3) / 3, mode="full")[: len(y)]
    out[:2] = [y[0], y[:2].mean()]
    return out


def target_at(y: np.ndarray, t: int, h: int) -> float:
    return float(np.log(y[t + h - 2: t + h + 1].mean() + EPS) - np.log(y[t - 2: t + 1].mean() + EPS))


def invert(pred_logratio: np.ndarray, levels: np.ndarray) -> np.ndarray:
    return np.clip((levels + EPS) * np.exp(pred_logratio) - EPS, 0, None)


def build_rows(S: np.ndarray, months: list[int], origins: range | list[int], horizons: range | list[int],
               max_target_idx: int | None = None):
    """Stack (skill, origin, horizon) rows. months[i] is the calendar month (1-12) of index i."""
    T = S.shape[1]
    X, y, meta = [], [], []
    for s in range(S.shape[0]):
        for t in origins:
            if t < MIN_HISTORY - 1:
                continue
            for h in horizons:
                ti = t + h
                if max_target_idx is not None and ti > max_target_idx:
                    continue
                tm = ((months[t] - 1 + h) % 12) + 1
                X.append(features_at(S[s], t, h, tm))
                y.append(target_at(S[s], t, h) if ti < T else np.nan)
                meta.append((s, t, h))
    return np.array(X, dtype=float), np.array(y, dtype=float), meta
