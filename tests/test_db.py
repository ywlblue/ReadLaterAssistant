from readlater.store import db


def test_default_db_path_is_the_real_database():
    # Guards the 12/18 refactor bug: a bulk rename turned this into data/readlater.store.db,
    # which would silently open a new, empty database when READLATER_DB is not set.
    assert db.DEFAULT_DB_PATH == "data/readlater.db"
