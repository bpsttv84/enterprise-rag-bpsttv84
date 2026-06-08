from src.ingestion.orchestrator import DocumentProcessor, IngestStats
from src.ingestion.sink import PreprocessingSink
from src.preprocessing.chunker import ChunkStrategy, DocumentChunker
from src.preprocessing.deduplicator import Deduplicator
from src.preprocessing.pii_redactor import PIIRedactor


def _make_processor(seen=None):
    sink = PreprocessingSink()
    processor = DocumentProcessor(
        redactor=PIIRedactor(),
        deduplicator=Deduplicator(),
        chunker=DocumentChunker(chunk_size=50, overlap=10),
        sink=sink,
        seen_hashes=seen,
    )
    return processor, sink


def test_process_file_produces_chunks_and_metadata(tmp_path):
    path = tmp_path / "doc.txt"
    path.write_text("A" * 200, encoding="utf-8")
    processor, sink = _make_processor()

    stats = processor.process_file(path, "hr", ChunkStrategy.FIXED)

    assert isinstance(stats, IngestStats)
    assert stats.chunks_produced == len(sink.items)
    assert stats.chunks_produced > 1
    assert stats.error is None
    assert stats.duplicate_skipped is False
    first_text, first_meta = sink.items[0]
    assert first_meta.department == "hr"
    assert first_meta.strategy == "fixed"
    assert first_meta.total_chunks == stats.chunks_produced
    assert first_meta.char_count == len(first_text)


def test_process_file_counts_pii(tmp_path):
    path = tmp_path / "pii.txt"
    path.write_text("Звоніть +380501234567 або пишіть user@mail.com", encoding="utf-8")
    processor, sink = _make_processor()

    stats = processor.process_file(path, "hr", ChunkStrategy.RECURSIVE)

    assert stats.pii_found == 2  # phone + email
    joined = " ".join(t for t, _ in sink.items)
    assert "+380501234567" not in joined
    assert "[PHONE]" in joined
    assert "user@mail.com" not in joined
    assert "[EMAIL]" in joined


def test_process_file_skips_duplicate(tmp_path):
    p1 = tmp_path / "a.txt"
    p1.write_text("identical content here", encoding="utf-8")
    p2 = tmp_path / "b.txt"
    p2.write_text("identical content here", encoding="utf-8")
    seen: set[str] = set()
    proc1, _ = _make_processor(seen)
    proc1.process_file(p1, "hr", ChunkStrategy.FIXED)
    proc2, sink2 = _make_processor(seen)

    stats = proc2.process_file(p2, "hr", ChunkStrategy.FIXED)

    assert stats.duplicate_skipped is True
    assert stats.chunks_produced == 0
    assert sink2.items == []


def test_process_file_empty_returns_error(tmp_path):
    path = tmp_path / "empty.txt"
    path.write_text("", encoding="utf-8")
    processor, sink = _make_processor()

    stats = processor.process_file(path, "hr", ChunkStrategy.FIXED)

    assert stats.chunks_produced == 0
    assert stats.error == "empty or unreadable"
    assert sink.items == []


def test_process_file_unsupported_extension_returns_error(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("a,b", encoding="utf-8")
    processor, sink = _make_processor()

    stats = processor.process_file(path, "hr", ChunkStrategy.FIXED)

    assert stats.chunks_produced == 0
    assert stats.error is not None
    assert sink.items == []
