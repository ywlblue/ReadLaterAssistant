"""One place that creates every table. Each table's SQL stays in its own store module."""
from readlater.store.chunks import connect_chunks
from readlater.store.events import connect_events
from readlater.store.items import connect
from readlater.store.reviews import connect_review


def init_db(db_path=None):
    """Create every table once. Safe to run again (CREATE TABLE IF NOT EXISTS + column migrations)."""
    for connect_fn in (connect, connect_chunks, connect_events, connect_review):
        connect_fn(db_path).close()
