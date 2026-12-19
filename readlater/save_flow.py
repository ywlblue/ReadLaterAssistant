"""The /save flow: save -> fetch + snapshot -> chunk + index (new items only) -> digest.

Plain Python orchestration, no HTTP. api.py turns the result into a response.
Each stage records its outcome on the item, so a failure later on never loses earlier work.
"""
import logging
import sqlite3
from dataclasses import dataclass
from typing import Optional

from chromadb.api.models.Collection import Collection

from readlater.ingest.chunks import process_document
from readlater.ingest.fetch import fetch_url
from readlater.ingest.save import record_digest, record_fetch, save_item, save_snapshot
from readlater.llm.digest import digest
from readlater.llm.model import LLMTimeOutException
from readlater.retrieval.index import build_index
from readlater.schemas import DigestParseError

logger = logging.getLogger(__name__)


@dataclass
class SaveOutcome:
    row: sqlite3.Row                     # the saved_items row after all stages
    index_warning: Optional[str] = None  # set when chunk/index failed; the save itself still counts


def save_flow(conn: sqlite3.Connection, url: str, origin_type: str, collection: Collection) -> SaveOutcome:
    """Raises InvalidUrlError for a bad URL. Fetch, index and digest failures are recorded, not raised."""
    result, created = save_item(conn, url, origin_type)
    index_warning = None

    if not result["content_text"]:
        fetch_result = fetch_url(result["url"])
        snapshot_path = save_snapshot(result["id"], fetch_result.raw_html) if fetch_result.ok else None
        result = record_fetch(conn, result["id"], fetch_result, snapshot_path)
        if created and result["content_text"]:
            try:
                process_document(conn, [result["id"]])
                build_index(collection, conn, item_id=result["id"])
            except Exception as e:
                logger.exception(str(e))
                index_warning = "Indexing failed."

    if not result["digest_json"] and result["content_text"]:
        err_msg = None
        summary = None
        try:
            summary = digest(result["content_text"])
        except LLMTimeOutException:
            err_msg = "llm_timeout"
        except DigestParseError as parsing_err:
            err_msg = parsing_err.reason
        except Exception as model_err:  # provider/API error: keep the item and its text, retry later
            logger.exception("digest failed item_id=%s", result["id"])
            err_msg = f"model_error: {type(model_err).__name__}"
        result = record_digest(conn, result["id"], summary, err_msg)

    return SaveOutcome(row=result, index_warning=index_warning)
