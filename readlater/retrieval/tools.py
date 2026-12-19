import logging
import sqlite3
from datetime import datetime

from chromadb.api.models.Collection import Collection
from pydantic import BaseModel

from readlater.store.db import get_connection
from readlater.retrieval.embeddings import embed_texts
from readlater.retrieval.index import retrieve
from readlater.store import items as items_store

MAX_DISTANCE = 0.6


class SearchHit(BaseModel):
    item_id: str
    title: str | None
    url: str
    saved_day: int
    snippet: str | None
    distance: float


class SavedItemSummary(BaseModel):
    item_id: str
    title: str | None
    url: str
    saved_at: str


def search_saved(query: str, collection: Collection, connection: sqlite3.Connection, k: int = 5, embed=embed_texts,
                 domain=None, since=None, until=None) -> list[SearchHit]:
    n_chunks = k * 4
    data = retrieve(query=query, collection=collection, k=n_chunks, embed=embed, domain=domain, since=since,
                    until=until)
    if not data or data[0]["distance"] > MAX_DISTANCE:
        return []

    unique_items = {}
    for item in data:
        item_id = item["item_id"]
        if item_id not in unique_items:
            unique_items[item_id] = {
                "distance": item["distance"],
                "saved_day": item["saved_day"],
                "text": item["text"]
            }

    top = list(unique_items.items())[:k]
    ids = [item_id for item_id, _ in top]
    rows = items_store.get_items(connection, ids)

    results = []
    titles = {r["id"]: r for r in rows}
    for item_id, hit in top:  # dict ensure the insertion order
        row = titles.get(item_id)
        if not row:
            logging.warning(f"Missing saved_item {item_id}")
            continue
        results.append(SearchHit(title=row["title"], item_id=item_id, url=row["url"],
                                 saved_day=hit["saved_day"], snippet=hit["text"][:200],
                                 distance=hit["distance"]))
    return results


def list_saves(connection: sqlite3.Connection, limit: int = 10,
               domain: str | None = None, since: datetime | None = None) -> list[SavedItemSummary]:
    saved_items = items_store.list_items(connection, limit, domain=domain,
                                         since=since.isoformat() if since is not None else None)

    results = []
    for item in saved_items:
        results.append(SavedItemSummary(item_id=item["id"], title=item["title"],
                                        url=item["url"], saved_at=item["saved_at"]))
    return results


if __name__ == '__main__':
    from readlater.retrieval.chroma_config import open_collection
    clt = open_collection()
    conn = get_connection()
    # llm_answer = search_saved("python", clt, conn)
    # print(llm_answer)

    items = list_saves(conn, domain="docs.python.org")
    print(items)
