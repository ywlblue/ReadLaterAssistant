from pathlib import Path

import chromadb

from readlater.retrieval.index import CHROMA_PATH, COLLECTION_NAME

ROOT = Path(__file__).resolve().parents[2]
QUERIES_PATH = ROOT / "eval" / "baseline.jsonl"


def setup_chroma():
    client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    return client.get_collection(COLLECTION_NAME)
