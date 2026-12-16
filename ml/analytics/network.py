"""MODEL 4 - skill relationship analysis via co-occurrence and network analysis.

Edges come only from co-mentions inside the same job description. For each
pair we compute count, Jaccard, lift, conditional probabilities and NPMI
(normalised pointwise mutual information, in [-1, 1]). An edge is kept when it
is both frequent (count >= min_count) and positively associated (NPMI >=
min_npmi); each skill additionally keeps its top-k associations so that rare
skills are not isolated. Graph metrics (weighted PageRank, degree, modularity
communities) are computed with NetworkX.
"""
from __future__ import annotations

import networkx as nx
import numpy as np
import pandas as pd
from scipy import sparse


def binary_matrix(js: pd.DataFrame, job_ids: list[int], skills: list[str]):
    jidx = {j: i for i, j in enumerate(job_ids)}
    sidx = {s: i for i, s in enumerate(skills)}
    rows = js["job_id"].map(jidx).values
    cols = js["skill"].map(sidx).values
    X = sparse.csr_matrix((np.ones(len(js), dtype=np.float32), (rows, cols)), shape=(len(job_ids), len(skills)))
    X.data[:] = 1
    return X


def cooccurrence(js: pd.DataFrame, job_ids: list[int], skills: list[str], min_count: int = 12,
                 min_npmi: float = 0.05, top_k: int = 3) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    X = binary_matrix(js, job_ids, skills)
    n = X.shape[0]
    C = (X.T @ X).toarray()
    counts = np.diag(C).copy()
    p = counts / n
    rows = []
    for i in range(len(skills)):
        for j in range(i + 1, len(skills)):
            c = C[i, j]
            if c < 3:
                continue
            pij = c / n
            pmi = np.log(pij / (p[i] * p[j]))
            npmi = pmi / -np.log(pij)
            rows.append((i, j, int(c), c / (counts[i] + counts[j] - c), float(np.exp(pmi)), npmi,
                         c / counts[i], c / counts[j]))
    df = pd.DataFrame(rows, columns=["i", "j", "count", "jaccard", "lift", "npmi", "p_j_given_i", "p_i_given_j"])
    keep = (df["count"] >= min_count) & (df["npmi"] >= min_npmi)
    # top-k per node (with a lower support floor) so niche skills stay connected
    cand = df[(df["count"] >= max(4, min_count // 3)) & (df["npmi"] > 0)]
    topk_idx = set()
    for col in ("i", "j"):
        topk_idx |= set(cand.sort_values("npmi", ascending=False).groupby(col).head(top_k).index)
    df = df[keep | df.index.isin(topk_idx)].copy()
    df["source"] = [skills[i] for i in df["i"]]
    df["target"] = [skills[j] for j in df["j"]]
    # edge weight blends association strength with evidence volume
    df["weight"] = df["npmi"].clip(lower=0) * np.log1p(df["count"]) / np.log1p(df["count"].max())
    return df.drop(columns=["i", "j"]).reset_index(drop=True), C, counts


def graph_metrics(edges: pd.DataFrame, skills: list[str]) -> pd.DataFrame:
    G = nx.Graph()
    G.add_nodes_from(skills)
    for r in edges.itertuples():
        G.add_edge(r.source, r.target, weight=float(r.npmi))
    pr = nx.pagerank(G, weight="weight")
    deg = dict(G.degree())
    comms = nx.community.greedy_modularity_communities(G, weight="weight", resolution=1.0)
    comm = {s: ci for ci, c in enumerate(comms) for s in c}
    btw = nx.betweenness_centrality(G, weight=None, k=min(80, len(skills)), seed=7)
    return pd.DataFrame({"pagerank": pd.Series(pr), "degree": pd.Series(deg),
                         "community": pd.Series(comm), "betweenness": pd.Series(btw)})


def prerequisite_edges(C: np.ndarray, counts: np.ndarray, skills: list[str], levels: dict[str, int],
                       min_cond: float = 0.55, min_gap: float = 0.15, min_count: int = 15) -> list[tuple[str, str, float]]:
    """Directed 'A tends to precede B' edges from asymmetric co-occurrence.

    A -> B when postings asking for B usually also ask for A (P(A|B) >= min_cond),
    but not vice-versa (P(A|B) - P(B|A) >= min_gap), and A is not a more
    advanced skill than B in the taxonomy.
    """
    out = []
    for a in range(len(skills)):
        for b in range(len(skills)):
            if a == b or C[a, b] < min_count:
                continue
            pa_b = C[a, b] / counts[b]
            pb_a = C[a, b] / counts[a]
            if pa_b >= min_cond and pa_b - pb_a >= min_gap and levels[skills[a]] <= levels[skills[b]]:
                out.append((skills[a], skills[b], float(pa_b)))
    return out
