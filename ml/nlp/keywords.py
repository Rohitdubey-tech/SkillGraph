"""TF-IDF keyword extraction for out-of-taxonomy term discovery.

Finds n-grams whose document frequency is rising between the previous and
recent windows but which no canonical skill alias covers - candidates for a
human to review and add to the taxonomy (the taxonomy is never auto-edited).
"""
from __future__ import annotations

import numpy as np
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer

from ml.nlp.extractor import find_skill_spans

_EXTRA_STOP = {"experience", "years", "team", "teams", "work", "strong", "ability", "including", "using", "build",
               "role", "join", "hiring", "skills", "knowledge", "plus", "nice", "bonus", "preferred", "requirements",
               "responsibilities", "benefits", "company", "products", "equal", "opportunity", "employer", "offer"}


def rising_terms(texts: list[str], is_recent: np.ndarray, is_prev: np.ndarray, top: int = 25) -> dict:
    vec = TfidfVectorizer(ngram_range=(1, 3), min_df=15, max_df=0.4, sublinear_tf=True,
                          stop_words=list(ENGLISH_STOP_WORDS | _EXTRA_STOP), token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9+#.-]{1,}\b")
    X = vec.fit_transform(texts)
    terms = np.array(vec.get_feature_names_out())
    present = (X > 0)
    df_r = np.asarray(present[is_recent].mean(axis=0)).ravel()
    df_p = np.asarray(present[is_prev].mean(axis=0)).ravel()
    tfidf_r = np.asarray(X[is_recent].mean(axis=0)).ravel()
    growth = (df_r - df_p) / np.maximum(df_p, 0.002)
    order = np.argsort(-(growth * tfidf_r))
    out = []
    for i in order:
        t = terms[i]
        if df_r[i] < 0.01 or growth[i] <= 0.25:
            continue
        covered = find_skill_spans(t) or find_skill_spans(t.upper()) or find_skill_spans(t.title())
        out.append({"term": t, "recent_df": round(100 * float(df_r[i]), 2), "previous_df": round(100 * float(df_p[i]), 2),
                    "growth": round(float(growth[i]), 2), "mean_tfidf": round(float(tfidf_r[i]), 4),
                    "in_taxonomy": bool(covered), "maps_to": sorted({c[2] for c in covered})})
        if len(out) >= top * 2:
            break
    novel = [o for o in out if not o["in_taxonomy"]][:top]
    known = [o for o in out if o["in_taxonomy"]][:top]
    return {"novel_candidates": novel, "rising_known_terms": known}
