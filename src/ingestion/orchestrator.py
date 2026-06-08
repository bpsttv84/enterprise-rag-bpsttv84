"""Ingestion orchestration. # Lesson 2 — load -> preprocess -> sink"""
from dataclasses import dataclass
from pathlib import Path

from src.ingestion.loader import load_file
from src.ingestion.sink import ChunkSink
from src.preprocessing.chunker import ChunkStrategy, DocumentChunker
from src.preprocessing.deduplicator import Deduplicator
from src.preprocessing.metadata import build_metadata
from src.preprocessing.pii_redactor import PIIRedactor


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
        self, path: Path, department: str, strategy: ChunkStrategy
    ) -> IngestStats:
        path = Path(path)
        text = load_file(path)
        if not text:
            return IngestStats(source_file=str(path), error="empty or unreadable")

        redacted, pii = self.redactor.redact(text)

        digest = self.deduplicator.exact_hash(redacted)
        if digest in self.seen_hashes:
            return IngestStats(
                source_file=str(path), pii_found=pii, duplicate_skipped=True
            )
        self.seen_hashes.add(digest)

        chunks = self.chunker.chunk(redacted, strategy)
        total = len(chunks)
        for idx, chunk in enumerate(chunks):
            meta = build_metadata(
                file_path=str(path),
                department=department,
                chunk_idx=idx,
                total=total,
                strategy=strategy.value,
                pii_count=pii,
                char_count=len(chunk),
            )
            self.sink.consume(chunk, meta)

        return IngestStats(source_file=str(path), chunks_produced=total, pii_found=pii)
