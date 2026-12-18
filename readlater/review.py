"""Review rules: which items to suggest, and the LLM-written reason. SQL lives in store/reviews.py."""
import logging
import sqlite3
from datetime import datetime, timedelta

from readlater.llm.model import get_response
from readlater.llm.prompts import recommendation_prompt
from readlater.schemas import SavedItemDigest
from readlater.store.reviews import list_review_candidates

logger = logging.getLogger(__name__)

POOL_SIZE, MAX_PICKS, COOLDOWN_DAYS = 30, 3, 14


def select_review(conn, now: datetime) -> list[sqlite3.Row]:
    cutoff = (now - timedelta(days=COOLDOWN_DAYS)).isoformat()
    return list_review_candidates(conn, POOL_SIZE, cutoff, MAX_PICKS)


def review_reason(row: dict, call_model=get_response) -> str:
    saved_item_digest = SavedItemDigest.model_validate_json(row["digest_json"])
    fallback = f"Saved on {row['saved_at'][:10]}, not opened yet: {saved_item_digest.summary}"
    text = (f"Title: {row['title']}\n"
            f"Summary: {saved_item_digest.summary}\n"
            f"Tags: {', '.join(saved_item_digest.tags)}")
    try:
        reason = (call_model(recommendation_prompt(), text) or "").strip()
        return reason or fallback
    except Exception as e:
        logger.warning("review_reason failed item_id=%s error=%s", row["id"], e)
        return fallback
