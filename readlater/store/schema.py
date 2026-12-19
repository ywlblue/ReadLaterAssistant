"""One place that creates every table. Each table's SQL stays in its own store module."""
import sqlite3
from typing import Optional

from readlater.store import chunks, events, items, reviews
from readlater.store.db import get_connection

TABLE_MODULES = (items, chunks, events, reviews)  # items first: other tables reference saved_items


def init_db(db_path: Optional[str] = None):
    """Create every table once. Safe to run again (CREATE TABLE IF NOT EXISTS + column migrations)."""
    conn = get_connection(db_path)
    try:
        for module in TABLE_MODULES:
            module.create_table(conn)
        conn.commit()
    finally:
        conn.close()


def open_db(db_path: Optional[str] = None) -> sqlite3.Connection:
    """For scripts and tests: make sure all tables exist, then return a connection the caller closes.
    The API does not need this; it runs init_db() once at startup and uses get_connection()."""
    init_db(db_path)
    return get_connection(db_path)
