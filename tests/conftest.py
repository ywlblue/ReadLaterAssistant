import pytest

from readlater.retrieval import chroma_config
from readlater.store import db


@pytest.fixture(autouse=True)
def isolate_storage(tmp_path, monkeypatch):
    """Every test gets its own SQLite file and Chroma folder; data/ is never touched."""
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "default.db"))
    monkeypatch.setattr(chroma_config, "CHROMA_PATH", tmp_path / "chroma")
