import sqlite3
from pathlib import Path

import chromadb
from chromadb.api.models.Collection import Collection

from readlater.ingest.chunks import Strategy
from readlater.retrieval.embeddings import embed_texts, EMBEDDING_MODEL
from readlater.store.chunks import iter_chunks_for_index
from readlater.store.schema import open_db

COLLECTION_NAME = f"chunks_{Strategy().strategy_info}_{EMBEDDING_MODEL}"
CHROMA_PATH = Path(__file__).resolve().parents[2] / "data" / "chroma"


def set_up_chroma():
    """Get or create the collection (for building the index). Readers use chroma_config.setup_chroma()."""
    client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def build_index(collection: Collection, conn: sqlite3.Connection, embed=embed_texts, item_id: str = None):
    for chunks in iter_chunks_for_index(conn, item_id=item_id):
        chunk_ids = []
        documents = []
        metadata_lists = []

        for chunk in chunks:
            chunk_ids.append(str(chunk["chunk_id"]))
            documents.append(chunk["chunk_content"])

            metadata = {
                "item_id": str(chunk["item_id"]),
                "url": chunk["url"],
                "domain": chunk["domain"],
                "saved_day": chunk["saved_day"],
                "saved_at_origin": chunk["saved_at_origin"],
                "chunk_index": chunk["chunk_index"],
            }

            metadata_lists.append({
                key: value
                for key, value in metadata.items()
                if value is not None
            })

        collection.upsert(
            ids=chunk_ids,
            documents=documents,
            embeddings=embed(documents),
            metadatas=metadata_lists,
        )
        print(f"upserted {collection.count()}")

    return collection.count()


def build_where(
        domain: str | None = None,
        since: int | None = None,
        until: int | None = None,
) -> dict | None:
    conditions = []

    if domain:
        conditions.append({"domain": domain})

    if since is not None:
        conditions.append({"saved_day": {"$gte": since}})

    if until is not None:
        conditions.append({"saved_day": {"$lte": until}})

    if not conditions:
        return None

    if len(conditions) == 1:
        return conditions[0]

    return {"$and": conditions}


def retrieve(query: str, collection: Collection, k: int, embed=embed_texts, domain=None, since=None, until=None):
    query_vector = embed([query])[0]
    result = collection.query(
        query_embeddings=[query_vector],
        n_results=k,
        where=build_where(domain, since, until),
    )
    # chunk_id、item_id、url、domain、saved_day、distance、text
    data = []
    for chunk_id, document, metadata, distance in zip(result["ids"][0], result["documents"][0],
                                                      result["metadatas"][0], result["distances"][0]):
        data.append({"chunk_id": chunk_id,
                     "item_id": metadata["item_id"],
                     "url": metadata["url"],
                     "domain": metadata["domain"],
                     "text": document,
                     "saved_day": metadata["saved_day"],
                     "distance": distance})

    return data


def make_dense_search(collection, embed=embed_texts):
    def search(query, k, **filters):
        return retrieve(query, collection, k, embed=embed, **filters)

    return search


if __name__ == '__main__':
    conn = open_db()
    clt = set_up_chroma()
    count = build_index(clt, conn)
    print(f"Result: {count}")
    conn.close()
    print("============TEST DOMAIN===============")
    data = retrieve("dynamic programming", clt, 5, domain="www.geeksforgeeks.org")
    print(data)
    print("\n\n\n")
    print("============TEST DATE===============")
    data = retrieve("dynamic programming", clt, 5, since=20261012, until=20261015)
    print(data)
