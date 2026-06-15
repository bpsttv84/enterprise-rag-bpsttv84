from fastapi.testclient import TestClient

from src.api.main import create_app
from src.ingestion.orchestrator import IngestStats
from src.query_service import QueryAnswer


class FakeQueryService:
    async def answer(self, query, department="general"):
        return QueryAnswer(
            answer="відповідь",
            sources=[{"chunk_id": "c1", "text": "контекст", "score": 0.9}],
            model_used="llama3.1:8b",
            complexity="simple",
            latency_ms=12.0,
            deterministic_passed=True,
        )


class FakeProcessor:
    def process_file(self, path, department, strategy):
        return IngestStats(source_file=path, chunks_produced=3, pii_found=1)


def test_health():
    client = TestClient(create_app())
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_query_ok():
    client = TestClient(create_app(query_service=FakeQueryService()))
    r = client.post("/api/v1/query", json={"query": "питання?", "department": "hr"})
    assert r.status_code == 200
    body = r.json()
    assert body["answer"] == "відповідь"
    assert body["model_used"] == "llama3.1:8b"
    assert body["complexity"] == "simple"
    assert body["sources"][0]["chunk_id"] == "c1"


def test_query_503_without_service():
    client = TestClient(create_app())
    r = client.post("/api/v1/query", json={"query": "q"})
    assert r.status_code == 503


def test_ingest_ok():
    client = TestClient(create_app(ingest_processor=FakeProcessor()))
    r = client.post("/api/v1/ingest", json={"file_path": "d.pdf", "department": "hr", "strategy": "recursive"})
    assert r.status_code == 200
    body = r.json()
    assert body["chunks_produced"] == 3
    assert body["pii_found"] == 1
