"""Chunking rules: split strategy, stable chunk ids. SQL lives in store/chunks.py."""
import hashlib
import sqlite3
from dataclasses import dataclass

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from readlater.store.chunks import count_by_item, insert_chunks, items_with_text
from readlater.store.items import ids_with_text
from readlater.store.schema import open_db


@dataclass
class Strategy:
    name: str = "recursive"
    chunk_size: int = 1000
    chunk_overlap: int = 50

    @property
    def strategy_info(self):
        return f"{self.name}_{self.chunk_size}_{self.chunk_overlap}"


def load_document(data: str, item_id: str, url: str) -> Document:
    return Document(
        page_content=data,
        metadata={"item_id": item_id, "url": url},
    )


def split_documents_with_strategy(docs: list[Document], strategy: Strategy) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        separators=["\n\n", "\n", "。", ". ", "！", "？", " ", ""],
        chunk_size=strategy.chunk_size,
        chunk_overlap=strategy.chunk_overlap,
        length_function=len,
    )
    return splitter.split_documents(docs)


def get_document_id(item_id: str, strategy: str, chunk_index: int, text_sha: str):
    context = f"{item_id}:{strategy}:{chunk_index}:{text_sha}"
    return hashlib.sha256(context.encode()).hexdigest()


def process_document(conn: sqlite3.Connection, item_ids: list[str]):
    """Split the given items into chunks and store them. The caller owns `conn` (open and close)."""
    if not item_ids:
        return

    rows = items_with_text(conn, item_ids)
    split_strategy = Strategy()
    strategy_info = split_strategy.strategy_info
    chunk_rows = []
    for row in rows:
        document = load_document(row["content_text"], row["id"], row["url"])
        split_docs = split_documents_with_strategy([document], strategy=split_strategy)
        text_sha = hashlib.sha256(row["content_text"].encode()).hexdigest()
        for index, doc in enumerate(split_docs):
            doc_id = get_document_id(row["id"], strategy_info, index, text_sha)
            chunk_rows.append((doc_id, row["id"], doc.page_content, index, strategy_info))
    insert_chunks(conn, chunk_rows)


if __name__ == '__main__':
    conn = open_db()
    process_document(conn, ids_with_text(conn))
    rows = count_by_item(conn)
    for row, count in rows:
        print(f"{row}: {count}")
    conn.close()
