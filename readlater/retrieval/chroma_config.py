"""The one place that knows where the Chroma index lives and what the collection is called."""
from pathlib import Path

import chromadb

from readlater.ingest.chunks import Strategy
from readlater.retrieval.embeddings import EMBEDDING_MODEL

CHROMA_PATH = Path(__file__).resolve().parents[2] / "data" / "chroma"
COLLECTION_NAME = f"chunks_{Strategy().strategy_info}_{EMBEDDING_MODEL}"


def open_collection():
    """Open the existing index. Raises if it is missing, so a wrong path fails loudly
    instead of silently searching an empty collection. Used by the API, evals and dev checks."""
    client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    return client.get_collection(COLLECTION_NAME)


def open_or_create_collection():
    """Only for building the index: creates the collection if it does not exist yet."""
    client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    return client.get_or_create_collection(name=COLLECTION_NAME, metadata={"hnsw:space": "cosine"})
