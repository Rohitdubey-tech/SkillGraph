"""Pytest fixtures: isolate API tests onto a snapshot of the local SQLite database."""
from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
for p in (str(ROOT), str(ROOT / "backend")):
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ.setdefault("SKILLGRAPH_SECRET", "pytest-skillgraph-secret-key")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")


@pytest.fixture(scope="session")
def test_db_path(tmp_path_factory) -> Path:
    src_db = ROOT / "backend" / "skillgraph.db"
    if not src_db.exists():
        pytest.skip("backend/skillgraph.db not found; run `python -m ml.pipeline` first")
    dst_db = tmp_path_factory.mktemp("db") / "test_skillgraph.db"
    with sqlite3.connect(src_db) as src, sqlite3.connect(dst_db) as dst:
        src.backup(dst)
    return dst_db


@pytest.fixture(scope="session")
def client(test_db_path: Path):
    os.environ["DATABASE_URL"] = f"sqlite:///{test_db_path}"
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as c:
        yield c
