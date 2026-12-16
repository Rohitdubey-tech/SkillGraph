"""End-to-end SkillGraph pipeline.

    python -m ml.pipeline                # real datasets in ml/datasets/raw if present, else synthetic demo
    python -m ml.pipeline --source synthetic
    python -m ml.pipeline --source raw   # only real data

Steps: collect -> clean -> extract (NLP) -> load PostgreSQL/SQLite -> demand
history -> emerging detection -> co-occurrence graph -> salary association ->
career profiles + learning paths -> clustering -> forecasting -> embeddings.
Every chart and statistic in the app is read from the tables written here.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from datetime import date, datetime
from multiprocessing import Pool

import numpy as np
import pandas as pd

from ml.config import MODELS_DIR, PROCESSED_DIR, ROOT

sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import insert, update  # noqa: E402

from app.database.session import Base, SessionLocal, engine  # noqa: E402
from app.models import (CareerRole, Company, DemandForecast, JobPosting, JobSkill, PipelineRun,  # noqa: E402
                        Skill, SkillCategory, SkillDemandHistory, SkillRelationship)
from ml.analytics.careers import ROLE_DESCRIPTIONS, learning_sequence, related_roles, role_profiles  # noqa: E402
from ml.analytics.demand import emerging_analysis, monthly_history, role_industry_breakdown, share_matrix  # noqa: E402
from ml.analytics.network import cooccurrence, graph_metrics, prerequisite_edges  # noqa: E402
from ml.analytics.salary import salary_premiums  # noqa: E402
from ml.clustering.roles import cluster_jobs  # noqa: E402
from ml.datasets import generate_synthetic, onet  # noqa: E402
from ml.datasets.loaders import load_raw_postings  # noqa: E402
from ml.nlp.extractor import SkillExtractor, extract_education, extract_experience, segment  # noqa: E402
from ml.nlp.keywords import rising_terms  # noqa: E402
from ml.nlp.taxonomy import CATEGORIES, SKILL_BY_NAME, SKILLS  # noqa: E402
from ml.preprocessing.clean import clean_text  # noqa: E402

_EX: SkillExtractor | None = None


def _process(rec: dict) -> dict:
    global _EX
    if _EX is None:
        _EX = SkillExtractor(use_spacy=False)
    text = clean_text(rec["description"])
    mentions = _EX.extract(text, already_clean=True)
    segs = segment(text)
    resp = [ln.strip("- ") for sec, ln in segs if sec == "responsibilities"][:8]
    return {
        "clean": text,
        "req_text": " ".join(ln for sec, ln in segs if sec in ("required", "preferred")),
        "mentions": [(m.skill, m.requirement, m.matched_text[:120], m.method, m.confidence) for m in mentions],
        "analysis": {"experience": extract_experience(text), "education": extract_education(text),
                     "responsibilities": resp,
                     "required_skills": sorted(m.skill for m in mentions if m.requirement == "required"),
                     "preferred_skills": sorted(m.skill for m in mentions if m.requirement == "preferred")},
    }


def log(msg: str, t0: float) -> None:
    print(f"[{time.time() - t0:6.1f}s] {msg}", flush=True)


def evaluate_extraction(records, results, truth) -> dict:
    tp = fp = fn = req_ok = req_n = 0
    per_skill = Counter()
    fp_c, fn_c = Counter(), Counter()
    for rec, res in zip(records, results):
        tr = truth.get(rec["external_id"])
        if tr is None:
            continue
        got = {m[0]: m[1] for m in res["mentions"]}
        for s, r in got.items():
            if s in tr:
                tp += 1; req_n += 1; req_ok += (tr[s] == r)
            else:
                fp += 1; fp_c[s] += 1
        for s in tr:
            if s not in got:
                fn += 1; fn_c[s] += 1
    if tp == 0:
        return {}
    p, r = tp / (tp + fp), tp / (tp + fn)
    return {"evaluated_on": "synthetic generator labels (not human annotation)", "precision": round(p, 4),
            "recall": round(r, 4), "f1": round(2 * p * r / (p + r), 4),
            "requirement_accuracy": round(req_ok / max(req_n, 1), 4),
            "top_false_positives": fp_c.most_common(8), "top_false_negatives": fn_c.most_common(8)}


def run(source: str = "auto", workers: int = 6, embeddings: bool = True) -> dict:
    t0 = time.time()
    started = datetime.now()
    # ------------------------------------------------------------ 1. collect
    records, truth = [], {}
    if source in ("auto", "raw"):
        records = load_raw_postings()
        log(f"loaded {len(records)} real postings from ml/datasets/raw", t0)
    if source == "synthetic" or (source == "auto" and not records):
        syn, truth = generate_synthetic.generate()
        records += syn
        log(f"generated {len(syn)} SYNTHETIC demo postings (source={generate_synthetic.SOURCE})", t0)
    if not records:
        raise SystemExit("no postings: add ml/datasets/raw/postings*.csv or use --source synthetic")
    onet_ref = onet.build()  # REAL reference data (occupation -> software); enriches aliases before extraction
    if onet_ref:
        log(f"O*NET {onet.VERSION}: {onet_ref['examples_mapped']}/{onet_ref['examples_total']} software examples "
            f"mapped onto {onet_ref['skills_covered']} skills", t0)

    # ------------------------------------------------- 2-9. clean + NLP extract
    with Pool(workers) as pool:
        results = pool.map(_process, records, chunksize=64)
    log(f"extracted skills from {len(results)} descriptions", t0)
    extraction_eval = evaluate_extraction(records, results, truth) if truth else {}
    if extraction_eval:
        log(f"extraction P={extraction_eval['precision']} R={extraction_eval['recall']} F1={extraction_eval['f1']}", t0)

    # --------------------------------------------------------- 10. load to DB
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    db = SessionLocal()
    cat_ids = {}
    for name, meta in CATEGORIES.items():
        c = SkillCategory(name=name, domain=meta["domain"], color=meta["color"])
        db.add(c); db.flush(); cat_ids[name] = c.id
    skill_ids = {}
    for s in SKILLS:
        o = (onet_ref or {}).get("skills", {}).get(s.name)
        row = Skill(name=s.name, slug=s.slug, category_id=cat_ids[s.category], kind=s.kind, level=s.level,
                    description=s.desc, aliases=[a.lstrip("!") for a in s.aliases],
                    onet_title=o["examples"][0] if o else None, esco_label=s.esco)
        db.add(row); db.flush(); skill_ids[s.name] = row.id
    comp_ids = {}
    comp_meta = {}
    for r in records:
        comp_meta.setdefault(r["company"], (r.get("industry"), r.get("company_size"), r["is_synthetic"]))
    for name, (ind, size, syn) in comp_meta.items():
        c = Company(name=name, industry=ind, size=size, is_synthetic=syn)
        db.add(c); db.flush(); comp_ids[name] = c.id
    db.commit()

    job_rows = []
    for i, (r, res) in enumerate(zip(records, results), start=1):
        job_rows.append({
            "id": i, "external_id": r["external_id"], "title": r["title"], "role": r["role"],
            "company_id": comp_ids[r["company"]], "location": r["location"], "country": r.get("country"),
            "remote": bool(r.get("remote")), "experience_level": r.get("experience_level"), "min_years": r.get("min_years"),
            "industry": r.get("industry"), "salary_min": r.get("salary_min"), "salary_max": r.get("salary_max"),
            "salary_currency": r.get("salary_currency"), "salary_usd_annual": r.get("salary_usd_annual"),
            "posted_date": date.fromisoformat(r["posted_date"]), "source": r["source"], "source_url": r.get("source_url"),
            "is_synthetic": r["is_synthetic"], "raw_description": r["description"], "clean_description": res["clean"],
            "analysis": res["analysis"],
        })
    for k in range(0, len(job_rows), 1000):
        db.execute(insert(JobPosting), job_rows[k:k + 1000])
    js_rows = [{"job_id": i, "skill_id": skill_ids[m[0]], "requirement_type": m[1], "matched_text": m[2],
                "method": m[3], "confidence": m[4]}
               for i, res in enumerate(results, start=1) for m in res["mentions"]]
    for k in range(0, len(js_rows), 5000):
        db.execute(insert(JobSkill), js_rows[k:k + 5000])
    db.commit()
    log(f"loaded {len(job_rows)} postings, {len(js_rows)} job-skill links", t0)

    # ------------------------------------------------------------ dataframes
    posts = pd.DataFrame([{"job_id": j["id"], "posted_date": j["posted_date"], "role": j["role"],
                           "industry": j["industry"] or "Unknown", "country": j["country"] or "Unknown",
                           "experience_level": j["experience_level"] or "Unknown",
                           "salary_usd_annual": j["salary_usd_annual"]} for j in job_rows])
    posts["period"] = pd.to_datetime(posts["posted_date"]).dt.to_period("M").dt.to_timestamp().dt.date
    # drop an incomplete trailing month (volume < 50% of the previous 6-month median)
    vol = posts.groupby("period").size()
    if len(vol) > 7 and vol.iloc[-1] < 0.5 * vol.iloc[-7:-1].median():
        posts = posts[posts["period"] != vol.index[-1]]
    js = pd.DataFrame([(i, m[0], m[1]) for i, res in enumerate(results, start=1) for m in res["mentions"]],
                      columns=["job_id", "skill", "requirement"])
    js = js[js["job_id"].isin(posts["job_id"])]
    n_posts = len(posts)

    # ------------------------------------------------ MODEL 2: demand history
    hist = monthly_history(posts, js)
    db.execute(insert(SkillDemandHistory), [
        {"skill_id": skill_ids[r.skill], "period": r.period, "mention_count": int(r.mention_count),
         "required_count": int(r.required_count), "posting_count": int(r.posting_count), "share": float(r.share)}
        for r in hist.itertuples()])
    # ------------------------------------------------ MODEL 3: emerging skills
    em = emerging_analysis(posts, js, hist)
    windows = em.attrs["windows"]
    brk = role_industry_breakdown(posts, js)
    totals = js.groupby("skill").agg(total=("job_id", "size"),
                                     req=("requirement", lambda s: int((s == "required").sum())))
    sal = salary_premiums(posts, js)
    log(f"demand history, trends ({(em.trend_label == 'Emerging').sum()} emerging), salary model done", t0)

    # ------------------------------------------------ MODEL 4: relationships
    skills_seen = sorted(js["skill"].unique())
    edges, C, counts = cooccurrence(js, posts["job_id"].tolist(), skills_seen)
    gm = graph_metrics(edges, skills_seen)
    levels = {s.name: s.level for s in SKILLS}
    prereqs = prerequisite_edges(C, counts, skills_seen, levels)
    rel_rows = []
    for r in edges.itertuples():
        a, b = skill_ids[r.source], skill_ids[r.target]
        pa, pb = (r.p_j_given_i, r.p_i_given_j)
        if a > b:
            a, b, pa, pb = b, a, pb, pa
        rel_rows.append({"source_skill_id": a, "target_skill_id": b, "cooccurrence_count": int(r.count),
                         "jaccard": float(r.jaccard), "npmi": float(r.npmi), "lift": float(r.lift),
                         "p_target_given_source": float(pa), "p_source_given_target": float(pb), "weight": float(r.weight)})
    db.execute(insert(SkillRelationship), rel_rows)
    log(f"co-occurrence graph: {len(skills_seen)} nodes, {len(rel_rows)} edges, {len(prereqs)} prerequisite links", t0)

    for s in SKILLS:
        o_stats = (onet_ref or {}).get("skills", {}).get(s.name)
        vals = {"stats": {"windows": windows, "onet": o_stats}}
        if s.name in totals.index:
            t = totals.loc[s.name]
            e = em.loc[s.name]
            vals.update({
                "total_mentions": int(t.total), "required_mentions": int(t.req),
                "posting_share": float(100 * t.total / n_posts), "recent_share": float(e.recent_share),
                "growth_rate": float(e.growth), "yoy_growth": None if pd.isna(e.yoy) else float(e.yoy),
                "trend_slope": float(e.slope), "trend_pvalue": float(e.pvalue), "trend_label": e.trend_label,
                "emerging_score": float(e.emerging_score), "demand_score": float(e.demand_score),
                "stats": {**brk.get(s.name, {}), "windows": windows, "previous_share": float(e.previous_share),
                          "recent_mentions": int(e.recent_mentions), "role_breadth": int(e.role_breadth),
                          "role_breadth_prev": int(e.role_breadth_prev), "industry_count": int(e.industries),
                          "monthly_growth_pct": float(e.monthly_growth_pct), "acceleration": float(e.acceleration),
                          "prerequisites": sorted({a for a, b, _ in prereqs if b == s.name}),
                          "unlocks": sorted({b for a, b, _ in prereqs if a == s.name}), "onet": o_stats},
            })
            if s.name in gm.index:
                g = gm.loc[s.name]
                vals.update({"pagerank": float(g.pagerank), "degree": int(g.degree), "community": int(g.community)})
                vals["stats"]["betweenness"] = float(g.betweenness)
            if s.name in sal.index:
                sr = sal.loc[s.name]
                vals.update({k: float(sr[k]) for k in ("salary_premium", "salary_premium_low", "salary_premium_high",
                                                       "median_salary_usd")})
                vals["salary_n"] = int(sr.salary_n)
        else:
            vals["trend_label"] = "No mentions"
        db.execute(update(Skill).where(Skill.id == skill_ids[s.name]).values(**vals))
    db.commit()

    # ------------------------------------------------ careers + learning paths
    profiles = role_profiles(posts, js)
    rel_roles = related_roles(profiles)
    role_tot = posts.groupby("role").size()
    rw_recent = posts[posts["period"].astype(str).isin(windows["recent"])].groupby("role").size() / \
        posts["period"].astype(str).isin(windows["recent"]).sum()
    rw_prev = posts[posts["period"].astype(str).isin(windows["previous"])].groupby("role").size() / \
        posts["period"].astype(str).isin(windows["previous"]).sum()
    med_sal = posts.groupby("role")["salary_usd_annual"].median()
    for role, prof in profiles.items():
        core = [p["skill"] for p in prof if p["tier"] in ("required", "optional")][:16]
        prev_map = {p["skill"]: p["prevalence"] for p in prof}
        path = learning_sequence(core, prereqs, levels, prev_map)
        db.add(CareerRole(
            name=role, slug=role.lower().replace(" ", "-"), description=ROLE_DESCRIPTIONS.get(role),
            posting_count=int(role_tot[role]), share=float(100 * role_tot[role] / n_posts),
            growth_rate=float(rw_recent.get(role, 0) / rw_prev.get(role, np.nan) - 1) if rw_prev.get(role) else None,
            median_salary_usd=None if pd.isna(med_sal.get(role)) else float(med_sal[role]),
            skill_profile=prof, learning_path=path, related_roles=rel_roles.get(role, []),
            onet_reference=onet.role_alignment(onet_ref, role, prof) if onet_ref else None))
    db.commit()

    # ------------------------------------------------ MODEL 6: clustering
    cl = cluster_jobs(posts, js)
    for k in range(0, len(cl["job_ids"]), 2000):
        ids = cl["job_ids"][k:k + 2000]
        labs = cl["labels"][k:k + 2000]
        for lab in set(labs):
            db.execute(update(JobPosting).where(JobPosting.id.in_([i for i, l in zip(ids, labs) if l == lab]))
                       .values(cluster_id=int(lab)))
    db.commit()
    role_clusters = {}
    for c in cl["clusters"]:
        role_clusters.setdefault(c["dominant_role"], []).append(c["cluster_id"])
    for role, cids in role_clusters.items():
        db.execute(update(CareerRole).where(CareerRole.name == role).values(cluster_ids=cids))
    db.commit()
    (MODELS_DIR / "clusters.json").write_text(json.dumps({k: v for k, v in cl.items() if k not in ("labels", "job_ids")}))
    log(f"clustering: k={cl['k']} silhouette={cl['silhouette']:.3f} ARI={cl['ari_vs_roles']:.3f} purity={cl['purity']:.3f}", t0)

    # ------------------------------------------------ MODEL 5: forecasting
    from ml.forecasting.train import run as run_forecast
    S = share_matrix(hist)
    fc_skills = totals[totals.total >= 40].index
    fr = run_forecast(S.loc[S.index.isin(fc_skills)])
    db.execute(insert(DemandForecast), [
        {"skill_id": skill_ids[r.skill], "model_name": r.model_name, "origin_period": r.origin_period,
         "target_period": r.target_period, "horizon": int(r.horizon), "predicted_share": float(r.predicted_share),
         "lower": float(r.lower), "upper": float(r.upper)} for r in fr.forecasts.itertuples()])
    db.commit()
    best = fr.metrics["models"][fr.best_model]["overall"]
    naive = fr.metrics["models"]["Naive (persistence)"]["overall"]
    log(f"forecasting: best={fr.best_model} RMSE={best['rmse']:.3f}pp (naive {naive['rmse']:.3f}pp)", t0)

    # ------------------------------------------------ keyword discovery
    texts = [r["clean"] for r in results]
    req_texts = [r["req_text"] for r in results]
    per = pd.to_datetime(pd.Series([j["posted_date"] for j in job_rows])).dt.to_period("M").dt.to_timestamp().dt.date.astype(str)
    kw = rising_terms(req_texts, per.isin(windows["recent"]).values, per.isin(windows["previous"]).values)
    (MODELS_DIR / "keyword_discovery.json").write_text(json.dumps(kw, indent=2))

    # ------------------------------------------------ MODEL 7: embeddings
    emb_backend = None
    existing = MODELS_DIR / "posting_embeddings.json"
    if not embeddings and existing.exists():  # reuse: postings and ids are unchanged between runs
        emb_backend = json.loads(existing.read_text()).get("backend") + " (reused)"
    if embeddings:
        # separate process: PyTorch + OpenMP pools from XGBoost/sklearn can deadlock in one process on macOS
        import subprocess
        out = subprocess.run([sys.executable, "-m", "ml.nlp.embed_postings"], cwd=str(ROOT), capture_output=True,
                             text=True, timeout=1800)
        emb_backend = (out.stdout.strip().splitlines() or ["failed"])[-1]
        if out.returncode != 0:
            print(out.stderr[-2000:])
        log(f"embedded postings with {emb_backend}", t0)

    report = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "sources": dict(Counter(r["source"] for r in records)),
        "reference_datasets": [{k: onet_ref[k] for k in ("dataset", "source_url", "license", "attribution", "rows",
                                                          "occupations", "examples_total", "examples_mapped",
                                                          "skills_covered")}] if onet_ref else [],
        "synthetic_postings": int(sum(r["is_synthetic"] for r in records)),
        "real_postings": int(sum(not r["is_synthetic"] for r in records)),
        "postings_analyzed": n_posts, "date_range": [str(posts["period"].min()), str(posts["period"].max())],
        "unique_skills": int(js["skill"].nunique()), "taxonomy_size": len(SKILLS),
        "job_skill_links": int(len(js)), "avg_skills_per_job": round(len(js) / n_posts, 2),
        "windows": windows, "extraction_eval": extraction_eval,
        "graph": {"nodes": len(skills_seen), "edges": len(rel_rows), "prerequisite_links": len(prereqs)},
        "clustering": {k: cl[k] for k in ("k", "silhouette", "ari_vs_roles", "purity", "silhouette_by_k", "n_features")},
        "forecast": {"best_model": fr.best_model, "skills_forecast": int(len(fc_skills)),
                     "overall": {m: v["overall"] for m, v in fr.metrics["models"].items()}},
        "embedding_backend": emb_backend, "nlp": "taxonomy matcher + context rules (batch); spaCy en_core_web_sm for single-document analysis",
        "runtime_seconds": round(time.time() - t0, 1),
    }
    (MODELS_DIR / "pipeline_report.json").write_text(json.dumps(report, indent=2, default=str))
    db.add(PipelineRun(started_at=started, finished_at=datetime.now(), sources=report["sources"], stats=report))
    db.commit()
    db.close()
    log("pipeline complete", t0)
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["auto", "raw", "synthetic"], default="auto")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--no-embeddings", action="store_true")
    a = ap.parse_args()
    run(a.source, a.workers, not a.no_embeddings)
