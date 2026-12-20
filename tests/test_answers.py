import json

import chromadb
import pytest

from readlater.retrieval.answers import answer

client = chromadb.EphemeralClient()


def fake_embed(texts): return [[1.0, 0.0, 0.0] for _ in texts]


def fake_call_model_1(instructions, query, json_mode): return json.dumps(
    {"answerable": True, "answer": "UDP is connectionless [1].", "used_refs": [1]})


def fake_call_model_2(instructions, query, json_mode): return json.dumps(
    {"answerable": True, "answer": "UDP is connectionless [2].", "used_refs": [2]})


def fake_call_model_invalid_ref(instructions, query, json_mode): return json.dumps(
    {"answerable": True, "answer": "UDP is connectionless [9].", "used_refs": [9]})


def fake_call_model_invalid_json(instructions, query, json_mode): return "Hello World"


def fake_call_model_must_not_run(instructions, query, json_mode):
    raise AssertionError("model should not be called")


def fake_call_model_empty_ref(instructions, query, json_mode): return json.dumps(
    {"answerable": False, "answer": "Bla bla bla.", "used_refs": []})


def fake_call_model_empty_response(instructions, query, json_mode): return {}


def fake_call_model_not_answerable_but_cites(instructions, query, json_mode): return json.dumps(
    {"answer": "The context covers DNS over QUIC, not the QUIC handshake [1].",
     "answerable": False, "used_refs": [1]})


def fake_call_model_missing_answerable(instructions, query, json_mode): return json.dumps(
    {"answer": "The context covers DNS over QUIC, not the QUIC handshake [1].",
     "used_refs": [1]})


@pytest.fixture
def collection():
    collection = client.get_or_create_collection(name="test", metadata={"hnsw:space": "cosine"})
    documents = ["UDP is connectionless.", "TCP is reliable."]
    collection.upsert(ids=["a1", "b1"],
                      documents=documents,
                      embeddings=fake_embed(documents),
                      metadatas=[{"domain": "go.dev", "saved_day": 20261012, "item_id": "A",
                                  "url": "https://www.test-A.com"},
                                 {"domain": "go.dev", "saved_day": 20261018, "item_id": "B",
                                  "url": "https://www.test-B.com"}
                                 ])

    yield collection
    client.delete_collection(collection.name)


def test_answer_success_with_ref_1(collection):
    result = answer("Test question", collection, embed=fake_embed, call_model=fake_call_model_1)
    assert len(result.sources) == 1
    assert result.sources[0].ref == 1

    source = result.sources[0]
    assert source.item_id == "A"
    assert source.url == "https://www.test-A.com"
    assert source.excerpt == "UDP is connectionless."
    assert not result.insufficient_evidence


def test_answer_success_with_ref_2(collection):
    result = answer("Test question", collection, embed=fake_embed, call_model=fake_call_model_2)
    assert len(result.sources) == 1
    assert result.sources[0].ref == 2

    source = result.sources[0]
    assert source.item_id == "B"
    assert source.url == "https://www.test-B.com"
    assert source.excerpt == "TCP is reliable."


def test_answer_failed_with_invalid_ref(collection):
    # An unknown source ref is malformed output: one retry, then a controlled model_error (not an exception).
    result = answer("Test question", collection, embed=fake_embed, call_model=fake_call_model_invalid_ref)
    assert result.sources == []
    assert result.insufficient_evidence
    assert result.layer == "model_error"


def test_answer_failed_with_invalid_json(collection):
    result = answer("Test question", collection, embed=fake_embed, call_model=fake_call_model_invalid_json)
    assert result.sources == []
    assert result.insufficient_evidence
    assert result.layer == "model_error"


def test_answer_exceed_max_distance(collection):
    result = answer("Test question", collection, embed=fake_embed, call_model=fake_call_model_must_not_run,
                    max_distance=-1, domain="none.com")
    assert result.sources == []
    assert result.insufficient_evidence
    assert result.top_distance is None
    assert result.layer == "retrieval"


def test_answer_with_empty_used_refs(collection):
    result = answer("Test question", collection, embed=fake_embed, call_model=fake_call_model_empty_ref)
    assert result.sources == []
    assert result.insufficient_evidence
    assert result.layer == "model"


def test_answer_with_retry(collection):
    result = answer("Test question", collection, embed=fake_embed, call_model=fake_call_model_empty_response)
    assert result.sources == []
    assert result.insufficient_evidence
    assert result.layer == "model_error"


def test_not_answerable_overrides_used_refs(collection):
    result = answer("How does QUIC's handshake work?", collection, embed=fake_embed,
                    call_model=fake_call_model_not_answerable_but_cites)
    assert result.insufficient_evidence
    assert result.sources == []
    assert result.layer == "model"


def test_missing_answerable(collection):
    result = answer("A question", collection, embed=fake_embed,
                    call_model=fake_call_model_missing_answerable)
    assert result.insufficient_evidence
    assert result.sources == []
    assert result.layer == "model_error"
