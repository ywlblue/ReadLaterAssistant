"""Save flow helpers: URL rules, status rules and snapshot files. SQL lives in store/items.py."""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from readlater.ingest.fetch import FetchResult
from readlater.schemas import SavedItemDigest
from readlater.store import items
from readlater.ingest.urls import domain_of, make_item_id, normalize_url

SNAPSHOT_PATH = Path(__file__).resolve().parents[2] / "data" / "snapshots"


def save_item(conn: sqlite3.Connection, url: str, origin_type: str = 'LIVE'):
    """Returns (row, created). Saving the same normalized URL again returns the existing row."""
    normalized = normalize_url(url)
    return items.insert_item(conn, make_item_id(normalized), url.strip(), normalized,
                             domain_of(normalized), datetime.now(timezone.utc).isoformat(), origin_type)


def record_fetch(conn: sqlite3.Connection, item_id: str, result: FetchResult, snapshot_path: Optional[str] = None):
    if result.ok:
        return items.mark_fetched(conn, item_id, result.title, result.text, snapshot_path, result.content_sha256)
    return items.mark_fetch_failed(conn, item_id, result.error)


def record_digest(conn: sqlite3.Connection, item_id: str, result: Optional[SavedItemDigest],
                  err_msg: Optional[str] = None):
    return items.set_digest(conn, item_id,
                            result.model_dump_json() if result else None,
                            "digested" if not err_msg else "digest_failed",
                            err_msg)


def save_snapshot(item_id: str, snapshot: bytes, folder: Path = SNAPSHOT_PATH) -> str:
    folder.mkdir(parents=True, exist_ok=True)
    filename = f"{item_id}.html"
    (folder / filename).write_bytes(snapshot)
    return filename
