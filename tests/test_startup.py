"""API startup on a machine that has no data/ yet (Docker first start, CI)."""
import logging
import subprocess
import sys
from pathlib import Path

from starlette.testclient import TestClient

from readlater import api
from readlater.retrieval import chroma_config

LOGGER = "readlater.retrieval.chroma_config"


def test_import_api_does_not_open_chroma():
    # New process: in this one, api is already imported.
    code = ("import chromadb\n"
            "def boom(*a, **k): raise RuntimeError('Chroma opened at import time')\n"
            "chromadb.PersistentClient = boom\n"
            "import readlater.api")
    result = subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).parents[1],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_first_start_creates_empty_index_and_warns(caplog):
    with caplog.at_level(logging.WARNING, logger=LOGGER):
        with TestClient(api.app):
            assert api.chroma_collection.count() == 0
    assert "Chroma index is empty" in caplog.text


def test_start_reuses_existing_index_without_warning(caplog):
    chroma_config.open_or_create_collection().add(ids=["c1"], embeddings=[[0.1, 0.2]], documents=["text"])
    with caplog.at_level(logging.WARNING, logger=LOGGER):
        with TestClient(api.app):
            assert api.chroma_collection.count() == 1
    assert "Chroma index is empty" not in caplog.text


def test_health_reports_counts():
    with TestClient(api.app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "items": 0, "chunks": 0}


def test_health_is_503_when_storage_is_broken(monkeypatch):
    with TestClient(api.app) as client:
        monkeypatch.setattr(api, "chroma_collection", None)
        response = client.get("/health")
    assert response.status_code == 503
