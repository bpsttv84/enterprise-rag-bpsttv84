"""Ingestion orchestration. # Lesson 2 — load -> preprocess -> sink"""
from dataclasses import dataclass
from pathlib import Path

import structlog

from src.ingestion.loader import load_file
from src.ingestion.sink import ChunkSink
from src.preprocessing.chunker import ChunkStrategy, DocumentChunker
from src.preprocessing.deduplicator import Deduplicator
from src.preprocessing.metadata import build_metadata
from src.preprocessing.pii_redactor import PIIRedactor

log = structlog.get_logger()


@dataclass
class IngestStats:
    source_file: str
    chunks_produced: int = 0
    pii_found: int = 0
    duplicate_skipped: bool = False
    error: str | None = None


class DocumentProcessor:
    """Оркестрирует load -> redact -> dedup(doc-level) -> chunk -> metadata -> sink."""

    def __init__(
        self,
        redactor: PIIRedactor,
        deduplicator: Deduplicator,
        chunker: DocumentChunker,
        sink: ChunkSink,
        seen_hashes: set[str] | None = None,
    ) -> None:
        self.redactor = redactor
        self.deduplicator = deduplicator
        self.chunker = chunker
        self.sink = sink
        self.seen_hashes = seen_hashes if seen_hashes is not None else set()

    def process_file(
        self, path: str | Path, department: str, strategy: ChunkStrategy
    ) -> IngestStats:
        path = Path(path)
        path_str = str(path)
        try:
            text = load_file(path)
        except ValueError as exc:  # неизвестное расширение — не валим прогон
            log.warning("unsupported_file", path=path_str, error=str(exc))
            return IngestStats(source_file=path_str, error=str(exc))

        if not text:
            log.warning("file_empty_or_unreadable", path=path_str)
            return IngestStats(source_file=path_str, error="empty or unreadable")

        redacted, pii = self.redactor.redact(text)

        digest = self.deduplicator.exact_hash(redacted)
        if digest in self.seen_hashes:
            log.info("duplicate_skipped", path=path_str)
            return IngestStats(
                source_file=path_str, pii_found=pii, duplicate_skipped=True
            )

        chunks = self.chunker.chunk(redacted, strategy)
        total = len(chunks)
        for idx, chunk in enumerate(chunks):
            meta = build_metadata(
                file_path=path_str,
                department=department,
                chunk_idx=idx,
                total=total,
                strategy=strategy.value,
                pii_count=pii,
                char_count=len(chunk),
            )
            self.sink.consume(chunk, meta)
        # Хеш фиксируем ТОЛЬКО после успешной отправки всех чанков в sink
        self.seen_hashes.add(digest)

        return IngestStats(source_file=path_str, chunks_produced=total, pii_found=pii)
