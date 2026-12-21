"""The one place that knows where the Chroma index lives and what the collection is called."""
import logging
from pathlib import Path

import chromadb

from readlater.ingest.chunks import Strategy
from readlater.retrieval.embeddings import EMBEDDING_MODEL

logger = logging.getLogger(__name__)

CHROMA_PATH = Path(__file__).resolve().parents[2] / "data" / "chroma"
COLLECTION_NAME = f"chunks_{Strategy().strategy_info}_{EMBEDDING_MODEL}"


def open_collection():
    """Open the existing index. Raises if it is missing, so a wrong path fails loudly
    instead of silently searching an empty collection. Used by evals and dev checks."""
    client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    return client.get_collection(COLLECTION_NAME)


def open_or_create_collection():
    """Creates the collection if it does not exist yet. Used to build the index and by open_for_api()."""
    client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    return client.get_or_create_collection(name=COLLECTION_NAME, metadata={"hnsw:space": "cosine"})


def open_for_api():
    """For API startup: a new environment (Docker, CI) has no index yet, so create an empty one.
    Warn while it is empty, because a wrong path looks the same as a first start."""
    collection = open_or_create_collection()
    if collection.count() == 0:
        logger.warning("Chroma index is empty path=%s collection=%s. Expected on a first start; "
                       "otherwise check the path or run python -m readlater.scripts.build_index",
                       CHROMA_PATH, COLLECTION_NAME)
    return collection
