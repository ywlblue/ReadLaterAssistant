import pytest

from readlater.llm.digest import digest
from readlater.llm.model import LLMTimeOutException
from readlater.schemas import DigestParseError


def test_digest_get_not_json_response():
    with pytest.raises(DigestParseError):
        digest("This is an article", call_model=lambda x, y, z: "not json")


def test_digest_get_timeout_exception():
    def raise_error_method(x, y, z):
        raise LLMTimeOutException("Timeout")

    with pytest.raises(LLMTimeOutException):
        digest("This is an article", call_model=raise_error_method)


