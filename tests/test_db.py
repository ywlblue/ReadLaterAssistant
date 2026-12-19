from pathlib import Path

from readlater.store import db


def test_default_db_path_is_the_real_database():
    # Guards the 12/18 refactor bug: a bulk rename turned this into data/readlater.store.db,
    # which would silently open a new, empty database when READLATER_DB is not set.
    path = Path(db.DEFAULT_DB_PATH)
    assert path.is_absolute()
    assert path == db.ROOT / "data" / "readlater.db"
    assert (db.ROOT / "readlater" / "store" / "db.py").exists()  # ROOT is the repo root
