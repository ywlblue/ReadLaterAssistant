"""Manual check: digest one article with the real model (needs OPENAI_API_KEY).

Run: python -m readlater.scripts.try_digest < article.txt
"""
import sys

from readlater.llm.digest import digest
from readlater.logging_config import setup_logging

if __name__ == '__main__':
    setup_logging()
    article = sys.stdin.read()
    print("=== ARTICLE ===")
    print(article)
    print("=== DIGEST ===")
    result = digest(article)
    print(f"Summary: {result.summary}")
    print(f"Tags: {result.tags}")
    print(f"Content Type: {result.content_type}")
