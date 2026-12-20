"""Unit tests for core ML modules (taxonomy, NLP extractor, demand, network, time-series)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ml.analytics.demand import emerging_analysis, monthly_history, windows
from ml.analytics.network import cooccurrence, graph_metrics, prerequisite_edges
from ml.feature_engineering.timeseries import (
    FEATURES,
    MIN_HISTORY,
    build_rows,
    features_at,
    invert,
    level_at,
    smoothed,
    target_at,
)
from ml.nlp.extractor import SkillExtractor, estimate_resume_years, extract_education, extract_experience
from ml.nlp.taxonomy import SKILL_BY_NAME, SKILLS, alias_table


def test_taxonomy_integrity_and_aliases():
    slugs = [s.slug for s in SKILLS]
    assert len(slugs) == len(set(slugs))
    table = alias_table()
    assert table["k8s"] == "Kubernetes"
    assert table["postgres"] == "PostgreSQL"
    assert "Python" in SKILL_BY_NAME


def test_nlp_extractor_sections_context_and_entities():
    ex = SkillExtractor(use_spacy=False)
    jd = (
        "Requirements:\n"
        "3+ years of experience with Python, Go, and SQL.\n"
        "Bachelor's degree in Statistics or Computer Science.\n"
        "Preferred:\n"
        "Kubernetes and RAG would be a big plus.\n"
        "Go to our careers page to apply.\n"
    )
    res = ex.analyze(jd, semantic=False)
    req = set(res["required_skills"])
    pref = set(res["preferred_skills"])
    assert {"Python", "Go", "SQL"}.issubset(req)
    assert {"Kubernetes", "RAG"}.issubset(pref)
    # "degree in Statistics" must not be treated as a skill mention
    assert "Statistics" not in req and "Statistics" not in pref
    assert res["experience"]["min_years"] == 3
    assert res["education"][0]["level"] == "Bachelor's"

    # False-positive guard for "Go" outside list context
    only_prose = ex.extract("Go to market quickly and go ahead with the launch.")
    assert all(m.skill != "Go" for m in only_prose)


def test_resume_experience_and_education_helpers():
    exp = extract_experience("Minimum 5 to 7 years of backend engineering experience required.")
    assert exp["min_years"] == 5 and exp["max_years"] == 7

    edu = extract_education("PhD in Machine Learning.\nMaster's in Computer Science.")
    assert [e["level"] for e in edu] == ["PhD", "Master's"]

    yrs = estimate_resume_years("Jan 2020 - Dec 2021: Analyst\nJan 2022 - Dec 2023: Engineer")
    assert yrs is not None and 3.5 <= yrs <= 4.1


def test_demand_and_emerging_classification():
    periods = pd.date_range("2024-01-01", periods=24, freq="MS").strftime("%Y-%m-01").tolist()
    posts_rows = []
    js_rows = []
    jid = 1
    for m_idx, p in enumerate(periods):
        for k in range(20):
            posts_rows.append({"job_id": jid, "period": p, "role": "ML Engineer" if k % 2 == 0 else "Data Scientist",
                               "industry": "Tech" if k % 2 == 0 else "Finance"})
            # Core skill: present in 70% of all postings
            if k < 14:
                js_rows.append({"job_id": jid, "skill": "Python", "requirement": "required"})
            # Emerging skill: low in first 18 months (1/20 = 5%), surges in last 6 months (6/20 = 30% -> actually <10% prev)
            if (m_idx < 18 and k == 0) or (m_idx >= 18 and k < 4):
                js_rows.append({"job_id": jid, "skill": "LangGraph", "requirement": "required"})
            # Rare skill: below min_support
            if m_idx == 23 and k == 0:
                js_rows.append({"job_id": jid, "skill": "RareTool", "requirement": "preferred"})
            jid += 1

    posts = pd.DataFrame(posts_rows)
    js = pd.DataFrame(js_rows)
    hist = monthly_history(posts, js)
    w = windows(periods)
    assert len(w["recent"]) == 6 and len(w["previous"]) == 6

    df = emerging_analysis(posts, js, hist, min_support=15)
    assert df.loc["Python", "trend_label"] == "Core"
    assert df.loc["LangGraph", "trend_label"] == "Emerging"
    assert df.loc["RareTool", "trend_label"] == "Insufficient data"


def test_cooccurrence_network_and_prerequisites():
    # Construct 30 postings where SkillB almost always co-occurs with SkillA (80%), but SkillA is broader
    rows = []
    for jid in range(1, 31):
        rows.append({"job_id": jid, "skill": "SkillA"})
        if jid <= 20:
            rows.append({"job_id": jid, "skill": "SkillB"})
        if jid <= 15:
            rows.append({"job_id": jid, "skill": "SkillC"})
    js = pd.DataFrame(rows)
    skills = ["SkillA", "SkillB", "SkillC"]
    edges, C, counts = cooccurrence(js, list(range(1, 31)), skills, min_count=4, min_npmi=-1.0, top_k=2)
    assert not edges.empty
    gm = graph_metrics(edges, skills)
    assert set(gm.index) == set(skills)
    assert np.isclose(gm["pagerank"].sum(), 1.0, atol=1e-4)

    levels = {"SkillA": 1, "SkillB": 2, "SkillC": 2}
    prereqs = prerequisite_edges(C, counts, skills, levels, min_cond=0.6, min_gap=0.2, min_count=10)
    assert any(a == "SkillA" and b == "SkillB" for a, b, _ in prereqs)


def test_timeseries_features_causality_and_inversion():
    y = np.linspace(1.0, 5.0, 24)
    t, h = 15, 3
    f = features_at(y, t, h, target_month=4)
    assert len(f) == len(FEATURES)

    # Causality: mutating future values beyond t must not affect features_at(y, t, h)
    y_future_perturbed = y.copy()
    y_future_perturbed[t + 1 :] = 99.0
    assert features_at(y_future_perturbed, t, h, target_month=4) == f

    tgt = target_at(y, t, h)
    lvl = level_at(y, t)
    recovered = invert(np.array([tgt]), np.array([lvl]))[0]
    expected = y[t + h - 2 : t + h + 1].mean()
    assert np.isclose(recovered, expected, atol=1e-6)

    sm = smoothed(y)
    assert len(sm) == len(y)
    X, y_tgt, meta = build_rows(np.vstack([y, y * 1.2]), list(range(1, 13)) * 2, range(MIN_HISTORY - 1, 18), [1, 3], max_target_idx=23)
    assert X.shape[1] == len(FEATURES)
    assert len(X) == len(y_tgt) == len(meta)
    assert not np.isnan(y_tgt).any()
