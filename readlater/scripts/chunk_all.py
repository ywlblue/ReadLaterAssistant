"""Split every saved item that has text into chunks (idempotent: existing chunks are kept).

Run: python -m readlater.scripts.chunk_all
"""
from readlater.ingest.chunks import process_document
from readlater.store.chunks import count_by_item
from readlater.store.items import ids_with_text
from readlater.store.schema import open_db

if __name__ == '__main__':
    conn = open_db()
    try:
        process_document(conn, ids_with_text(conn))
        for item_id, count in count_by_item(conn):
            print(f"{item_id}: {count}")
    finally:
        conn.close()
