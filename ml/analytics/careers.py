"""Career path intelligence: role skill profiles, dependencies and learning sequences."""
from __future__ import annotations

import heapq
from collections import defaultdict

import numpy as np
import pandas as pd

ROLE_DESCRIPTIONS = {
    "Data Scientist": "Builds statistical and machine-learning models to answer business questions and drive decisions.",
    "Data Analyst": "Turns data into insight through querying, analysis, dashboards and stakeholder communication.",
    "ML Engineer": "Takes models from notebook to production: training pipelines, serving, monitoring and MLOps.",
    "AI Engineer": "Builds LLM-powered products: retrieval, agents, evaluation and integration with foundation models.",
    "Data Engineer": "Designs the pipelines, warehouses and lakehouses that make data reliable and available.",
    "Software Engineer": "Designs, builds and maintains software services and applications.",
    "DevOps Engineer": "Automates delivery and runs reliable infrastructure with containers, CI/CD and IaC.",
    "Cloud Engineer": "Designs and operates secure, cost-efficient cloud environments.",
    "Security Engineer": "Protects systems and data through detection, response and secure architecture.",
    "BI Developer": "Builds semantic models, enterprise reports and self-service BI.",
}


def role_profiles(posts: pd.DataFrame, js: pd.DataFrame, required_min: float = 0.40, optional_min: float = 0.12) -> dict:
    jr = js.merge(posts[["job_id", "role"]], on="job_id")
    tot = posts.groupby("role").size()
    out = {}
    for role, g in jr.groupby("role"):
        n = tot[role]
        agg = g.groupby("skill").agg(count=("job_id", "size"),
                                     req=("requirement", lambda s: (s == "required").mean()))
        agg["prevalence"] = agg["count"] / n
        agg = agg.sort_values("prevalence", ascending=False)
        profile = []
        for sk, r in agg.iterrows():
            if r.prevalence < 0.04:
                continue
            tier = "required" if r.prevalence >= required_min else ("optional" if r.prevalence >= optional_min else "niche")
            profile.append({"skill": sk, "prevalence": round(100 * float(r.prevalence), 1), "count": int(r["count"]),
                            "required_ratio": round(float(r.req), 2), "tier": tier})
        out[role] = profile
    return out


def related_roles(profiles: dict, top: int = 3) -> dict:
    skills = sorted({p["skill"] for prof in profiles.values() for p in prof})
    idx = {s: i for i, s in enumerate(skills)}
    roles = list(profiles)
    M = np.zeros((len(roles), len(skills)))
    for r, prof in enumerate(roles):
        for p in profiles[prof]:
            M[r, idx[p["skill"]]] = p["prevalence"]
    M /= np.linalg.norm(M, axis=1, keepdims=True) + 1e-9
    S = M @ M.T
    return {roles[i]: [{"role": roles[j], "similarity": round(float(S[i, j]), 3)}
                       for j in np.argsort(-S[i]) if j != i][:top] for i in range(len(roles))}


def learning_sequence(target_skills: list[str], prereqs: list[tuple[str, str, float]], levels: dict[str, int],
                      prevalence: dict[str, float]) -> list[dict]:
    """Topologically order skills: prerequisites first, then by level and market prevalence."""
    sset = set(target_skills)
    parents = defaultdict(set)
    children = defaultdict(set)
    for a, b, _ in prereqs:
        if a in sset and b in sset:
            parents[b].add(a)
            children[a].add(b)
    indeg = {s: len(parents[s]) for s in sset}
    heap = [(levels.get(s, 2), -prevalence.get(s, 0), s) for s in sset if indeg[s] == 0]
    heapq.heapify(heap)
    depth = {s: 0 for s in sset}
    order = []
    while heap:
        _, _, s = heapq.heappop(heap)
        order.append(s)
        for c in children[s]:
            depth[c] = max(depth[c], depth[s] + 1)
            indeg[c] -= 1
            if indeg[c] == 0:
                heapq.heappush(heap, (levels.get(c, 2), -prevalence.get(c, 0), c))
    for s in sset - set(order):  # cycles (should not happen given level constraint)
        order.append(s)
    stage_names = {0: "Foundation", 1: "Core", 2: "Advanced", 3: "Specialization"}
    out = []
    for i, s in enumerate(order):
        stage = min(3, max(depth[s], levels.get(s, 2) - 1))
        out.append({"step": i + 1, "skill": s, "stage": stage_names[stage],
                    "depends_on": sorted(parents[s]), "prevalence": prevalence.get(s)})
    return out
