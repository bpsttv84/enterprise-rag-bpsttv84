"""Qdrant wrapper. # Lesson 8 — versioned collection, payload indexes, multi-tenant filter"""
from dataclasses import dataclass

import structlog
from qdrant_client import QdrantClient
from qdrant_client import models as qm

log = structlog.get_logger()


@dataclass
class ScoredChunk:
    chunk_id: str
    score: float
    text: str
    payload: dict


class QdrantWrapper:
    """Тонкая обёртка над Qdrant: коллекция с HNSW, payload-индексы, фильтр по department."""

    def __init__(self, collection: str, dim: int, client: QdrantClient) -> None:
        self._client = client
        self._collection = collection
        self._dim = dim

    def ensure_collection(self) -> None:
        if self._client.collection_exists(self._collection):
            return
        self._client.create_collection(
            collection_name=self._collection,
            vectors_config=qm.VectorParams(size=self._dim, distance=qm.Distance.COSINE),
            hnsw_config=qm.HnswConfigDiff(m=16, ef_construct=100),
        )
        # payload-индексы для фильтрации (мультитенантность + актуальность)
        for field, schema in (
            ("department", qm.PayloadSchemaType.KEYWORD),
            ("source_id", qm.PayloadSchemaType.KEYWORD),
            ("created_at", qm.PayloadSchemaType.KEYWORD),
        ):
            self._client.create_payload_index(self._collection, field, field_schema=schema)
        log.info("collection_created", name=self._collection, dim=self._dim)

    def upsert_points(self, points: list[qm.PointStruct]) -> None:
        if not points:
            return
        for start in range(0, len(points), 100):  # батчами по 100
            self._client.upsert(self._collection, points=points[start : start + 100])

    def scroll_all(self, batch: int = 256) -> list[tuple[str, str, str]]:
        """Выгрузить все (chunk_id, text, department) — для построения BM25-индекса при старте."""
        out: list[tuple[str, str, str]] = []
        offset = None
        while True:
            points, offset = self._client.scroll(
                self._collection, with_payload=True, limit=batch, offset=offset
            )
            out.extend(
                (
                    str(p.id),
                    (p.payload or {}).get("text", ""),
                    (p.payload or {}).get("department", ""),
                )
                for p in points
            )
            if offset is None:
                break
        return out

    def search(
        self, vector: list[float], department: str | None = None, top_k: int = 5
    ) -> list[ScoredChunk]:
        query_filter = None
        if department:
            query_filter = qm.Filter(
                must=[qm.FieldCondition(key="department", match=qm.MatchValue(value=department))]
            )
        res = self._client.query_points(
            self._collection, query=vector, limit=top_k, query_filter=query_filter,
            with_payload=True,
        )
        return [
            ScoredChunk(
                chunk_id=str(p.id),
                score=p.score,
                text=(p.payload or {}).get("text", ""),
                payload=p.payload or {},
            )
            for p in res.points
        ]
