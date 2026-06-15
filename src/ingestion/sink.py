"""Chunk sinks — шов между ingestion и индексацией."""
from typing import Protocol

from src.preprocessing.metadata import ChunkMetadata


class ChunkSink(Protocol):
    """Приёмник готовых чанков. Реализации: PreprocessingSink (сейчас), QdrantIndexSink (Фаза 3)."""

    def consume(self, chunk_text: str, metadata: ChunkMetadata) -> None: ...


class PreprocessingSink:
    """Заглушка-приёмник: копит (текст, метаданные). В Фазе 3 заменяется QdrantIndexSink."""

    def __init__(self) -> None:
        self.items: list[tuple[str, ChunkMetadata]] = []

    def consume(self, chunk_text: str, metadata: ChunkMetadata) -> None:
        self.items.append((chunk_text, metadata))
