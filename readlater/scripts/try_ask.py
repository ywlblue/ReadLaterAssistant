"""Manual check: ask one question against the real index (needs OPENAI_API_KEY).

Run: python -m readlater.scripts.try_ask "What is the difference between TCP and UDP?"
"""
import sys

from readlater.retrieval.answers import answer
from readlater.retrieval.chroma_config import open_collection

if __name__ == '__main__':
    question = " ".join(sys.argv[1:]) or "What is the difference between TCP and UDP?"
    print(answer(question, open_collection()))
