"""QdrantIndexSink — реализует ChunkSink: embed + upsert в Qdrant. # Lesson 3/8 — sink seam"""
import uuid
from dataclasses import asdict

from qdrant_client import models as qm

from src.embeddings.embedder import Embedder
from src.preprocessing.metadata import ChunkMetadata
from src.vectordb.qdrant_client import QdrantWrapper


class QdrantIndexSink:
    """Приёмник чанков из DocumentProcessor: векторизует и кладёт в Qdrant.

    Совместим с протоколом ChunkSink (метод consume(chunk_text, metadata)).
    """

    def __init__(self, embedder: Embedder, qdrant: QdrantWrapper) -> None:
        self._embedder = embedder
        self._qdrant = qdrant

    def consume(self, chunk_text: str, metadata: ChunkMetadata) -> None:
        vector = self._embedder.embed_text(chunk_text)
        payload = asdict(metadata)
        payload["text"] = chunk_text  # храним оригинальный текст для контекста
        point = qm.PointStruct(id=str(uuid.uuid4()), vector=vector, payload=payload)
        self._qdrant.upsert_points([point])
