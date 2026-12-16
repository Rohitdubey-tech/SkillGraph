"""MODEL 6 - job role clustering: discover job families from skill combinations.

Binary posting x skill matrix -> TF-IDF weighting -> TruncatedSVD (LSA) ->
L2 normalise -> K-Means, k chosen by silhouette. Clusters are labelled by
their most distinctive skills (lift vs. corpus) and the dominant posted role,
and compared against posted roles with purity and Adjusted Rand Index.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA, TruncatedSVD
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import normalize

from ml.analytics.network import binary_matrix


def cluster_jobs(posts: pd.DataFrame, js: pd.DataFrame, k_range=range(6, 15), seed: int = 7) -> dict:
    counts = js["skill"].value_counts()
    skills = counts[counts >= 20].index.tolist()
    js_f = js[js["skill"].isin(skills)]
    job_ids = posts["job_id"].tolist()
    X = binary_matrix(js_f, job_ids, skills)
    Xt = TfidfTransformer(sublinear_tf=True).fit_transform(X)
    svd = TruncatedSVD(n_components=min(40, len(skills) - 1), random_state=seed)
    Z = normalize(svd.fit_transform(Xt))
    rng = np.random.default_rng(seed)
    sample = rng.choice(len(Z), size=min(3000, len(Z)), replace=False)
    scores = {}
    models = {}
    for k in k_range:
        km = KMeans(n_clusters=k, n_init=8, random_state=seed).fit(Z)
        scores[k] = float(silhouette_score(Z[sample], km.labels_[sample]))
        models[k] = km
    best_k = max(scores, key=scores.get)
    labels = models[best_k].labels_
    roles = posts["role"].values
    ari = float(adjusted_rand_score(roles, labels))
    Xd = X.toarray()
    base = Xd.mean(axis=0) + 1e-9
    clusters = []
    purity_num = 0
    for c in range(best_k):
        m = labels == c
        prev = Xd[m].mean(axis=0)
        lift = prev / base
        score = prev * np.log(lift + 1e-9)
        top = np.argsort(-score)[:6]
        role_counts = pd.Series(roles[m]).value_counts()
        purity_num += int(role_counts.iloc[0])
        clusters.append({
            "cluster_id": c, "size": int(m.sum()),
            "label": f"{role_counts.index[0]} family" if role_counts.iloc[0] / m.sum() >= 0.5 else
                     " / ".join(skills[i] for i in top[:2]) + " hybrid",
            "dominant_role": role_counts.index[0], "dominant_share": round(float(role_counts.iloc[0] / m.sum()), 3),
            "role_mix": {r: int(v) for r, v in role_counts.head(4).items()},
            "top_skills": [{"skill": skills[i], "prevalence": round(100 * float(prev[i]), 1), "lift": round(float(lift[i]), 2)}
                           for i in top],
        })
    pca = PCA(n_components=2, random_state=seed).fit_transform(Z)
    pts_idx = rng.choice(len(Z), size=min(1600, len(Z)), replace=False)
    points = [{"x": round(float(pca[i, 0]), 4), "y": round(float(pca[i, 1]), 4), "cluster": int(labels[i]),
               "role": str(roles[i])} for i in pts_idx]
    return {
        "k": best_k, "silhouette_by_k": scores, "silhouette": scores[best_k], "ari_vs_roles": ari,
        "purity": purity_num / len(labels), "n_features": len(skills), "svd_explained_variance": float(svd.explained_variance_ratio_.sum()),
        "clusters": clusters, "points": points, "labels": labels.tolist(), "job_ids": job_ids,
    }
