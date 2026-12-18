from readlater.store.chunks import connect_chunks
from readlater.events import connect_events
from readlater.store.reviews import connect_review
from readlater.store.items import connect


def init_db(db_path=None):
    """Create every table once. Safe to run again (CREATE TABLE IF NOT EXISTS)."""
    for connect_fn in (connect, connect_chunks, connect_events, connect_review):
        connect_fn(db_path).close()
