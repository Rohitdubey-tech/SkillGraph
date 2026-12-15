"""Sentence embeddings used for semantic similarity (MODEL 7 and skill normalisation).

Primary backend: Sentence Transformers (all-MiniLM-L6-v2, 384-d).
Fallback backend: TF-IDF (word + char n-grams) projected with TruncatedSVD
(latent semantic analysis), fitted on the job corpus. The backend in use is
always reported to the API so results are never presented as something they
are not.
"""
from __future__ import annotations

import json
import pickle
from pathlib import Path

import numpy as np

from ml.config import EMBEDDING_MODEL, MODELS_DIR


class Embedder:
    def __init__(self, prefer_transformer: bool = True):
        self.backend = None
        self.model = None
        self.lsa = None
        if prefer_transformer:
            try:
                from sentence_transformers import SentenceTransformer  # noqa: WPS433
                self.model = SentenceTransformer(EMBEDDING_MODEL, device="cpu")
                self.backend = f"sentence-transformers:{EMBEDDING_MODEL.split('/')[-1]}"
            except Exception:  # noqa: BLE001 - optional heavy dependency / offline
                self.model = None
        if self.model is None:
            path = MODELS_DIR / "lsa_embedder.pkl"
            if path.exists():
                with open(path, "rb") as f:
                    self.lsa = pickle.load(f)
                self.backend = "tfidf-lsa"

    @property
    def available(self) -> bool:
        return self.model is not None or self.lsa is not None

    def fit_fallback(self, corpus: list[str], dims: int = 256) -> None:
        """Fit and persist the LSA fallback on the job corpus."""
        from sklearn.decomposition import TruncatedSVD
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.pipeline import FeatureUnion, make_pipeline

        feats = FeatureUnion([
            ("word", TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=40000, sublinear_tf=True)),
            ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=5, max_features=40000,
                                     sublinear_tf=True)),
        ])
        pipe = make_pipeline(feats, TruncatedSVD(n_components=dims, random_state=7))
        pipe.fit(corpus)
        with open(MODELS_DIR / "lsa_embedder.pkl", "wb") as f:
            pickle.dump(pipe, f)
        if self.model is None:
            self.lsa = pipe
            self.backend = "tfidf-lsa"

    def encode(self, texts: list[str], batch_size: int = 64) -> np.ndarray:
        if self.model is not None:
            v = self.model.encode(texts, batch_size=batch_size, show_progress_bar=False,
                                  normalize_embeddings=True, convert_to_numpy=True)
            return v.astype(np.float32)
        if self.lsa is not None:
            v = self.lsa.transform(texts)
            v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-9
            return v.astype(np.float32)
        raise RuntimeError("No embedding backend available")


_EMBEDDER: Embedder | None = None


def get_embedder() -> Embedder:
    global _EMBEDDER
    if _EMBEDDER is None:
        _EMBEDDER = Embedder()
    return _EMBEDDER


def save_matrix(name: str, ids: list[int], mat: np.ndarray, backend: str) -> None:
    np.save(MODELS_DIR / f"{name}.npy", mat)
    Path(MODELS_DIR / f"{name}.json").write_text(json.dumps({"ids": ids, "backend": backend}))


def load_matrix(name: str):
    p = MODELS_DIR / f"{name}.npy"
    if not p.exists():
        return None, None, None
    meta = json.loads((MODELS_DIR / f"{name}.json").read_text())
    return np.load(p), meta["ids"], meta["backend"]
