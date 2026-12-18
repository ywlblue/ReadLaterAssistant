"""SQL for the chunks table. No splitting logic here."""
import sqlite3
from typing import Iterator, Optional

from readlater.store.db import get_connection

SCHEMA = """
CREATE TABLE IF NOT EXISTS chunks (
    id TEXT PRIMARY KEY,
    item_id TEXT NOT NULL REFERENCES saved_items(id),
    content_text TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    strategy TEXT,
    UNIQUE(item_id, chunk_index, strategy)
)
"""


def connect_chunks(db_path: Optional[str] = None) -> sqlite3.Connection:
    conn = get_connection(db_path)
    conn.execute(SCHEMA)
    conn.commit()
    return conn


def items_with_text(conn: sqlite3.Connection, item_ids: list[str]) -> list[sqlite3.Row]:
    """Saved items from `item_ids` that have non-empty content_text."""
    if not item_ids:
        return []
    placeholders = ",".join(["?"] * len(item_ids))
    return conn.execute(f"""
        SELECT * FROM saved_items
        WHERE id IN ({placeholders})
          AND content_text IS NOT NULL
          AND TRIM(content_text) != ''
    """, item_ids).fetchall()


def insert_chunks(conn: sqlite3.Connection, rows: list[tuple[str, str, str, int, str]]):
    """rows: (id, item_id, content_text, chunk_index, strategy). Existing ids are ignored, so re-runs add nothing."""
    conn.executemany("INSERT OR IGNORE INTO chunks (id, item_id, content_text, chunk_index, strategy) "
                     "VALUES (?, ?, ?, ?, ?)", rows)
    conn.commit()


def count_by_item(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute("SELECT item_id, COUNT(*) FROM chunks GROUP BY item_id;").fetchall()


def iter_chunks_for_index(conn: sqlite3.Connection, batch_size: int = 100,
                          item_id: Optional[str] = None) -> Iterator[list[dict]]:
    """Chunks joined with their item's metadata, in batches, for writing to Chroma."""
    chunk_query = """
        SELECT
            c.id AS chunk_id,
            c.content_text AS chunk_content,
            c.item_id AS item_id,
            s.url AS url,
            s.domain AS domain,
            CAST(strftime('%Y%m%d', s.saved_at) AS INTEGER) AS saved_day,
            s.saved_at_origin AS saved_at_origin,
            c.chunk_index AS chunk_index
        FROM saved_items s
        INNER JOIN chunks c ON s.id = c.item_id
    """
    params = []
    if item_id:
        chunk_query += " WHERE s.id = ?"
        params.append(item_id)
    cursor = conn.execute(chunk_query, params)
    while rows := cursor.fetchmany(batch_size):
        yield [dict(row) for row in rows]
