import pytest
from qdrant_client import QdrantClient
from qdrant_client import models as qm

from src.vectordb.qdrant_client import QdrantWrapper

DIM = 4


@pytest.fixture
def wrapper():
    w = QdrantWrapper("test_docs", DIM, QdrantClient(location=":memory:"))
    w.ensure_collection()
    return w


def _point(pid, vec, dept):
    return qm.PointStruct(id=pid, vector=vec, payload={"text": f"t{pid}", "department": dept})


def test_ensure_collection_idempotent(wrapper):
    wrapper.ensure_collection()  # повторный вызов не падает


def test_upsert_and_search_all(wrapper):
    wrapper.upsert_points([
        _point(1, [1, 0, 0, 0], "hr"),
        _point(2, [0, 1, 0, 0], "hr"),
        _point(3, [0, 0, 1, 0], "legal"),
    ])
    res = wrapper.search([1, 0, 0, 0], top_k=10)
    assert len(res) == 3
    assert res[0].text == "t1"  # ближайший


def test_search_filters_by_department(wrapper):
    wrapper.upsert_points([
        _point(1, [1, 0, 0, 0], "hr"),
        _point(2, [0, 1, 0, 0], "hr"),
        _point(3, [0, 0, 1, 0], "legal"),
    ])
    res = wrapper.search([1, 0, 0, 0], department="hr", top_k=10)
    assert len(res) == 2
    assert all(r.payload["department"] == "hr" for r in res)
