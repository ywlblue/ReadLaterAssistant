"""Write every chunk in SQLite into the Chroma index (upsert, so re-running adds no duplicates).
Run chunk_all first if chunks are missing.

Run: python -m readlater.scripts.build_index
"""
from readlater.retrieval.chroma_config import open_or_create_collection
from readlater.retrieval.index import build_index
from readlater.store.schema import open_db

if __name__ == '__main__':
    conn = open_db()
    try:
        count = build_index(open_or_create_collection(), conn)
        print(f"Result: {count}")
    finally:
        conn.close()
