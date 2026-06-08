from datetime import datetime

from src.preprocessing.metadata import ChunkMetadata, build_metadata


def test_build_metadata_fills_all_fields():
    md = build_metadata(
        file_path="docs/policy.pdf",
        department="hr",
        chunk_idx=2,
        total=5,
        strategy="recursive",
        pii_count=3,
        char_count=128,
    )
    assert isinstance(md, ChunkMetadata)
    assert md.source_file == "docs/policy.pdf"
    assert md.department == "hr"
    assert md.chunk_index == 2
    assert md.total_chunks == 5
    assert md.strategy == "recursive"
    assert md.pii_found == 3
    assert md.char_count == 128
    # source_id — детерминированный SHA-256 от пути (64 hex-символа)
    assert len(md.source_id) == 64
    # created_at — валидный ISO 8601
    datetime.fromisoformat(md.created_at)


def test_source_id_is_deterministic_per_file():
    a = build_metadata("a.pdf", "hr", 0, 1, "fixed", 0)
    b = build_metadata("a.pdf", "legal", 1, 2, "fixed", 0)
    assert a.source_id == b.source_id  # один файл → один source_id
