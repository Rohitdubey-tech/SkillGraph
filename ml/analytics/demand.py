"""MODEL 2 - skill demand analysis and MODEL 3 - emerging skill detection."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from ml.config import RECENT_WINDOW, TREND_WINDOW


def monthly_history(posts: pd.DataFrame, js: pd.DataFrame) -> pd.DataFrame:
    """Per skill and month: mentions, required mentions, postings that month and share (%)."""
    totals = posts.groupby("period").size().rename("posting_count")
    j = js.merge(posts[["job_id", "period"]], on="job_id")
    g = j.groupby(["skill", "period"]).agg(mention_count=("job_id", "size"),
                                           required_count=("requirement", lambda s: int((s == "required").sum())))
    g = g.reset_index()
    # complete grid so months with zero mentions are explicit zeros, not gaps
    grid = pd.MultiIndex.from_product([sorted(js["skill"].unique()), totals.index], names=["skill", "period"])
    g = g.set_index(["skill", "period"]).reindex(grid, fill_value=0).reset_index()
    g = g.merge(totals.reset_index(), on="period")
    g["share"] = 100.0 * g["mention_count"] / g["posting_count"]
    return g.sort_values(["skill", "period"]).reset_index(drop=True)


def share_matrix(hist: pd.DataFrame) -> pd.DataFrame:
    return hist.pivot(index="skill", columns="period", values="share").sort_index(axis=1)


def windows(periods: list) -> dict:
    periods = sorted(periods)
    recent = periods[-RECENT_WINDOW:]
    prev = periods[-2 * RECENT_WINDOW:-RECENT_WINDOW]
    yago = periods[-RECENT_WINDOW - 12:-12] if len(periods) >= RECENT_WINDOW + 12 else []
    return {"recent": recent, "previous": prev, "year_ago": yago, "trend": periods[-TREND_WINDOW:]}


def emerging_analysis(posts: pd.DataFrame, js: pd.DataFrame, hist: pd.DataFrame, min_support: int = 20) -> pd.DataFrame:
    """Classify each skill's trajectory from historical observations.

    growth      = mean share in the recent window / mean share in the previous window - 1
    yoy         = recent window vs the same months one year earlier
    slope       = OLS slope of log(share) over the last TREND_WINDOW months, with p-value
    breadth     = number of job roles in which the skill appears in >=5% of postings (recent vs previous)
    Labels:
      Emerging  growth >= 25%, significant positive slope (p<0.05), previous share < 10% (not already mainstream)
      Growing   growth >= 10% and positive slope (p<0.10)
      Declining growth <= -10% and negative slope (p<0.10), or year-over-year <= -25% with a
                significant (p<0.01) downward slope over the full history
      Core      share >= 20% and none of the above
      Stable    otherwise
    Support = max(mentions in recent window, mentions in previous window); skills below `min_support`
    are 'Insufficient data' (a declining skill keeps support from its earlier window). Emerging also
    requires >= min_support mentions in the recent window itself.
    """
    S = share_matrix(hist)
    M = hist.pivot(index="skill", columns="period", values="mention_count").sort_index(axis=1)
    w = windows(list(S.columns))
    eps = 0.05
    recent = S[w["recent"]].mean(axis=1)
    prev = S[w["previous"]].mean(axis=1)
    yago = S[w["year_ago"]].mean(axis=1) if w["year_ago"] else prev * np.nan
    growth = (recent - prev) / prev.clip(lower=0.25)
    yoy = (recent - yago) / yago.clip(lower=0.25)
    recent_mentions = M[w["recent"]].sum(axis=1)
    prev_mentions = M[w["previous"]].sum(axis=1)

    x = np.arange(len(w["trend"]))
    xl = np.arange(S.shape[1])
    long_slope, long_p = {}, {}
    for sk, row in S.iterrows():
        r = stats.linregress(xl, np.log(row.values + eps))
        long_slope[sk], long_p[sk] = r.slope, r.pvalue
    slopes, pvals, accel, tst = {}, {}, {}, {}
    for sk, row in S[w["trend"]].iterrows():
        y = np.log(row.values + eps)
        r = stats.linregress(x, y)
        slopes[sk], pvals[sk] = r.slope, r.pvalue
        tst[sk] = r.slope / r.stderr if r.stderr > 0 else 0.0
        half = len(x) // 2
        a = stats.linregress(x[:half], y[:half]).slope
        b = stats.linregress(x[half:], y[half:]).slope
        accel[sk] = b - a

    # breadth across roles
    jr = js.merge(posts[["job_id", "period", "role", "industry"]], on="job_id")
    role_tot_r = posts[posts["period"].isin(w["recent"])].groupby("role").size()
    role_tot_p = posts[posts["period"].isin(w["previous"])].groupby("role").size()
    br_r = jr[jr["period"].isin(w["recent"])].groupby(["skill", "role"]).size().div(role_tot_r, level="role")
    br_p = jr[jr["period"].isin(w["previous"])].groupby(["skill", "role"]).size().div(role_tot_p, level="role")
    breadth_r = (br_r >= 0.05).groupby(level="skill").sum()
    breadth_p = (br_p >= 0.05).groupby(level="skill").sum()
    ind_r = jr[jr["period"].isin(w["recent"])].groupby("skill")["industry"].nunique()

    df = pd.DataFrame({
        "recent_share": recent, "previous_share": prev, "growth": growth, "yoy": yoy,
        "slope": pd.Series(slopes), "pvalue": pd.Series(pvals), "acceleration": pd.Series(accel),
        "recent_mentions": recent_mentions, "previous_mentions": prev_mentions,
        "long_slope": pd.Series(long_slope), "long_pvalue": pd.Series(long_p),
        "role_breadth": breadth_r.reindex(S.index).fillna(0).astype(int),
        "role_breadth_prev": breadth_p.reindex(S.index).fillna(0).astype(int),
        "industries": ind_r.reindex(S.index).fillna(0).astype(int),
    })
    df["monthly_growth_pct"] = (np.exp(df["slope"]) - 1) * 100

    def label(r):
        if max(r.recent_mentions, r.previous_mentions) < min_support:
            return "Insufficient data"
        if (r.growth >= 0.25 and r.slope > 0 and r.pvalue < 0.05 and r.previous_share < 10
                and r.recent_mentions >= min_support):
            return "Emerging"
        if r.growth >= 0.10 and r.slope > 0 and r.pvalue < 0.10:
            return "Growing"
        if r.growth <= -0.10 and r.slope < 0 and r.pvalue < 0.10:
            return "Declining"
        # long-run decline: down >= 25% year over year with a significant full-history downward trend
        if not pd.isna(r.yoy) and r.yoy <= -0.25 and r.long_slope < 0 and r.long_pvalue < 0.01:
            return "Declining"
        if r.recent_share >= 20:
            return "Core"
        return "Stable"

    df["trend_label"] = df.apply(label, axis=1)
    # emerging score: mean percentile of growth, trend t-strength and breadth gain; 0 without support
    tstat = pd.Series(tst).reindex(df.index)
    comp = pd.DataFrame({
        "g": df["growth"].rank(pct=True),
        "t": tstat.rank(pct=True),
        "b": (df["role_breadth"] - df["role_breadth_prev"]).rank(pct=True),
        "a": df["acceleration"].rank(pct=True),
    })
    score = 100 * (0.45 * comp["g"] + 0.3 * comp["t"] + 0.15 * comp["b"] + 0.10 * comp["a"])
    score[df["recent_mentions"] < min_support] = 0
    score[df["growth"] <= 0] *= 0.5
    df["emerging_score"] = score.round(1)
    df["demand_score"] = (100 * df["recent_share"].rank(pct=True)).round(1)
    df.attrs["windows"] = {k: [str(p) for p in v] for k, v in w.items()}
    return df


def role_industry_breakdown(posts: pd.DataFrame, js: pd.DataFrame) -> dict[str, dict]:
    jr = js.merge(posts[["job_id", "role", "industry", "experience_level"]], on="job_id")
    role_tot = posts.groupby("role").size()
    out: dict[str, dict] = {}
    for sk, g in jr.groupby("skill"):
        roles = (g.groupby("role").size() / role_tot).dropna().sort_values(ascending=False)
        inds = g.groupby("industry").size().sort_values(ascending=False)
        lv = g.groupby("experience_level").size()
        out[sk] = {
            "roles": [{"role": r, "prevalence": round(100 * v, 1), "count": int(g[g.role == r].shape[0])}
                      for r, v in roles.items()],
            "industries": [{"industry": i, "count": int(c), "share": round(100 * c / len(g), 1)} for i, c in inds.items()],
            "levels": {k: int(v) for k, v in lv.items()},
            "required_ratio": round(float((g["requirement"] == "required").mean()), 3),
        }
    return out
