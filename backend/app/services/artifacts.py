"""Access to pipeline artifacts (JSON reports, embeddings) and NLP singletons."""
from __future__ import annotations

import json
import threading
from functools import lru_cache

import numpy as np

from ml.config import MODELS_DIR

_lock = threading.Lock()
_cache: dict[str, tuple[float, object]] = {}


def load_json(name: str, default=None):
    p = MODELS_DIR / name
    if not p.exists():
        return default
    mt = p.stat().st_mtime
    hit = _cache.get(name)
    if hit and hit[0] == mt:
        return hit[1]
    data = json.loads(p.read_text())
    _cache[name] = (mt, data)
    return data


@lru_cache(maxsize=1)
def extractor():
    from ml.nlp.extractor import SkillExtractor
    return SkillExtractor(use_spacy=True, embedder=embedder())


@lru_cache(maxsize=1)
def embedder():
    from ml.nlp.embeddings import Embedder
    e = Embedder()
    return e if e.available else None


_post_vecs = {"mt": None, "mat": None, "ids": None, "backend": None}


def posting_embeddings():
    """(matrix, ids, backend) - reloads if the pipeline re-ran."""
    from ml.nlp.embeddings import load_matrix
    p = MODELS_DIR / "posting_embeddings.npy"
    if not p.exists():
        return None, None, None
    with _lock:
        if _post_vecs["mt"] != p.stat().st_mtime:
            mat, ids, backend = load_matrix("posting_embeddings")
            _post_vecs.update(mt=p.stat().st_mtime, mat=mat, ids=np.array(ids), backend=backend)
    return _post_vecs["mat"], _post_vecs["ids"], _post_vecs["backend"]
