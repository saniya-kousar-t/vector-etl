import pytest
from src.chunker import semantic_chunks
from src.ingest import ingest, MODEL
from src.store import get_collection
from src.query import search


@pytest.fixture(scope="module")
def col(tmp_path_factory):
    path = str(tmp_path_factory.mktemp("chroma"))
    c = get_collection(path=path, name="test_docs", reset=True)
    ingest(collection=c)
    return c


def test_chunks_are_nonempty_and_bounded():
    text = open("data/raw/hr/leave_policy.md", encoding="utf-8").read()
    chunks = semantic_chunks(text, MODEL, max_chars=1000)
    assert chunks
    assert all(0 < len(c) <= 1200 for c in chunks)


def test_ingest_is_idempotent(col):
    before = col.count()
    ingest(collection=col)
    assert col.count() == before


def test_department_filter(col):
    res = search("vacation days", department="hr", k=5, collection=col)
    assert res and all(r["meta"]["department"] == "hr" for r in res)


def test_access_tier_filter(col):
    res = search("salary ranges", max_tier=1, k=10, collection=col)
    assert res and all(r["meta"]["access_tier"] <= 1 for r in res)