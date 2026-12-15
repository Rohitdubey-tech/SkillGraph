"""Shared paths and settings for the SkillGraph ML layer."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ML_DIR = ROOT / "ml"
RAW_DIR = ML_DIR / "datasets" / "raw"
PROCESSED_DIR = ML_DIR / "datasets" / "processed"
MODELS_DIR = ML_DIR / "saved_models"

for _d in (RAW_DIR, PROCESSED_DIR, MODELS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{ROOT / 'backend' / 'skillgraph.db'}")

# Analysis windows (months). Emerging detection compares the most recent
# RECENT_WINDOW complete months against the RECENT_WINDOW months before them.
RECENT_WINDOW = 6
TREND_WINDOW = 12
MAX_FORECAST_HORIZON = 12  # never forecast further than a third of ~3 years of history

EMBEDDING_MODEL = os.getenv("SKILLGRAPH_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
