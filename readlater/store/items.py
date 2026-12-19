"""SQL for the saved_items table. Plain values in, rows out; no URL rules, no file IO."""
import sqlite3
from typing import Optional

from readlater.store.db import get_connection

SCHEMA = """
CREATE TABLE IF NOT EXISTS saved_items (
    id             TEXT PRIMARY KEY,
    url            TEXT NOT NULL,
    normalized_url TEXT NOT NULL UNIQUE,
    domain         TEXT NOT NULL,
    title          TEXT,
    content_text   TEXT,
    digest_json    TEXT,
    status         TEXT NOT NULL DEFAULT 'saved',
    error          TEXT,
    saved_at       TEXT NOT NULL,
    saved_at_origin TEXT,
    snapshot_path TEXT,
    content_sha256 TEXT
)
"""


def run_migration(conn: sqlite3.Connection):
    new_columns = [("saved_at_origin", "TEXT"), ("snapshot_path", "TEXT"), ("content_sha256", "TEXT")]
    rows = conn.execute("PRAGMA table_info(saved_items)").fetchall()
    existing_columns = set(row["name"] for row in rows)
    for col_name, col_type in new_columns:
        if col_name not in existing_columns:
            conn.execute(f"ALTER TABLE saved_items ADD COLUMN {col_name} {col_type};")


def connect(db_path: Optional[str] = None) -> sqlite3.Connection:
    conn = get_connection(db_path)
    conn.execute(SCHEMA)
    run_migration(conn)
    conn.commit()
    return conn


def get_item(conn: sqlite3.Connection, item_id: str) -> Optional[sqlite3.Row]:
    return conn.execute("SELECT * FROM saved_items WHERE id = ?", (item_id,)).fetchone()


def insert_item(conn: sqlite3.Connection, item_id: str, url: str, normalized_url: str,
                domain: str, saved_at: str, saved_at_origin: str):
    """Insert once; a second insert of the same item is ignored. Returns (row, created)."""
    cursor = conn.execute(
        "INSERT OR IGNORE INTO saved_items (id, url, normalized_url, domain, saved_at, saved_at_origin) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (item_id, url, normalized_url, domain, saved_at, saved_at_origin),
    )
    conn.commit()
    return get_item(conn, item_id), cursor.rowcount == 1


def count_items(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM saved_items").fetchone()[0]


def mark_fetched(conn: sqlite3.Connection, item_id: str, title: Optional[str], text: str,
                 snapshot_path: Optional[str], content_sha256: Optional[str]):
    conn.execute(
        "UPDATE saved_items SET title = ?, content_text = ?, status = 'fetched', error = NULL, "
        "snapshot_path = ?, content_sha256 = ? "
        "WHERE id = ?",
        (title, text, snapshot_path, content_sha256, item_id)
    )
    conn.commit()
    return get_item(conn, item_id)


def mark_fetch_failed(conn: sqlite3.Connection, item_id: str, error: Optional[str]):
    conn.execute("UPDATE saved_items SET status = 'fetch_failed', error = ? WHERE id = ?",
                 (error, item_id))
    conn.commit()
    return get_item(conn, item_id)


def set_digest(conn: sqlite3.Connection, item_id: str, digest_json: Optional[str],
               status: str, error: Optional[str]):
    conn.execute("UPDATE saved_items SET digest_json = ?, status = ?, error = ? WHERE id = ?",
                 (digest_json, status, error, item_id))
    conn.commit()
    return get_item(conn, item_id)


def get_items(conn: sqlite3.Connection, item_ids: list[str]) -> list[sqlite3.Row]:
    if not item_ids:
        return []
    placeholders = ",".join("?" * len(item_ids))  # "?,?,?"
    return conn.execute(f"SELECT * FROM saved_items WHERE id IN ({placeholders})", item_ids).fetchall()


def list_items(conn: sqlite3.Connection, limit: int, domain: Optional[str] = None,
               since: Optional[str] = None) -> list[sqlite3.Row]:
    """Newest first. `since` is ISO text compared with saved_at."""
    query = "SELECT * FROM saved_items"
    conditions = []
    params = []
    if domain is not None:
        conditions.append("domain = ?")
        params.append(domain)
    if since is not None:
        conditions.append("saved_at >= ?")
        params.append(since)
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY saved_at DESC LIMIT ?"
    params.append(limit)
    return conn.execute(query, params).fetchall()


def ids_with_text(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute("SELECT id FROM saved_items WHERE content_text IS NOT NULL").fetchall()
    return [row["id"] for row in rows]
