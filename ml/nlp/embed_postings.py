"""Embed every job posting (run as its own process by the pipeline).

Writes saved_models/posting_embeddings.npy (+ .json with ids and backend).
Prints the backend name on the last stdout line.
"""
from __future__ import annotations

import sys

from ml.config import ROOT

sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import select  # noqa: E402

from app.database.session import SessionLocal  # noqa: E402
from app.models import JobPosting  # noqa: E402
from ml.nlp.embeddings import Embedder, save_matrix  # noqa: E402


def main() -> None:
    db = SessionLocal()
    rows = db.execute(select(JobPosting.id, JobPosting.clean_description).order_by(JobPosting.id)).all()
    db.close()
    ids = [r[0] for r in rows]
    texts = [r[1] for r in rows]
    emb = Embedder()
    emb.fit_fallback(texts)  # always fit the light-weight TF-IDF/LSA fallback
    vecs = emb.encode([t[:1500] for t in texts])
    save_matrix("posting_embeddings", ids, vecs, emb.backend)
    print(emb.backend)


if __name__ == "__main__":
    main()
