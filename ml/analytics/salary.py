"""Salary association by skill (only where salary data exists).

A ridge regression of log(annual USD salary) on role, seniority and country
indicators plus skill indicators. exp(coef)-1 is the salary *association*
with a skill holding those controls fixed - not a causal effect. 95% intervals
come from a bootstrap over postings. Skills with < min_n salaried postings are
not estimated.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge


def salary_premiums(posts: pd.DataFrame, js: pd.DataFrame, min_n: int = 60, n_boot: int = 40, seed: int = 7) -> pd.DataFrame:
    sal = posts.dropna(subset=["salary_usd_annual"])
    if len(sal) < 200:
        return pd.DataFrame()
    js_s = js[js["job_id"].isin(sal["job_id"])]
    counts = js_s["skill"].value_counts()
    skills = counts[counts >= min_n].index.tolist()
    X_sk = (js_s[js_s["skill"].isin(skills)].assign(v=1)
            .pivot_table(index="job_id", columns="skill", values="v", fill_value=0)
            .reindex(sal["job_id"]).fillna(0))
    ctrl = pd.get_dummies(sal.set_index("job_id")[["role", "experience_level", "country"]].astype(str), drop_first=True)
    X = pd.concat([ctrl.astype(float), X_sk.astype(float)], axis=1).values
    y = np.log(sal["salary_usd_annual"].values)
    model = Ridge(alpha=1.0).fit(X, y)
    k = ctrl.shape[1]
    coef = model.coef_[k:]
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(y), len(y))
        boots.append(Ridge(alpha=1.0).fit(X[idx], y[idx]).coef_[k:])
    B = np.array(boots)
    med_with = {s: float(sal.set_index("job_id").loc[X_sk.index[X_sk[s] == 1], "salary_usd_annual"].median()) for s in skills}
    return pd.DataFrame({
        "skill": skills,
        "salary_premium": np.expm1(coef),
        "salary_premium_low": np.expm1(np.percentile(B, 2.5, axis=0)),
        "salary_premium_high": np.expm1(np.percentile(B, 97.5, axis=0)),
        "salary_n": [int(counts[s]) for s in skills],
        "median_salary_usd": [med_with[s] for s in skills],
    }).set_index("skill")
