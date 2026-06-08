"""Chunk metadata model and builder. # Lesson 3 — metadata enrichment"""
import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class ChunkMetadata:
    source_id: str
    source_file: str
    department: str
    chunk_index: int
    total_chunks: int
    strategy: str
    char_count: int
    pii_found: int
    created_at: str


def build_metadata(
    file_path: str,
    department: str,
    chunk_idx: int,
    total: int,
    strategy: str,
    pii_count: int,
    char_count: int = 0,
) -> ChunkMetadata:
    """Собрать метаданные одного чанка."""
    source_id = hashlib.sha256(file_path.encode("utf-8")).hexdigest()
    return ChunkMetadata(
        source_id=source_id,
        source_file=file_path,
        department=department,
        chunk_index=chunk_idx,
        total_chunks=total,
        strategy=strategy,
        char_count=char_count,
        pii_found=pii_count,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
