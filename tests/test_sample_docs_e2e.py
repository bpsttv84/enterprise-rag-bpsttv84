"""Offline e2e по демо-документам: load → redact → dedup → chunk. Без зовнішніх сервісів."""
from pathlib import Path

from src.ingestion.orchestrator import DocumentProcessor
from src.ingestion.sink import PreprocessingSink
from src.preprocessing.chunker import ChunkStrategy, DocumentChunker
from src.preprocessing.deduplicator import Deduplicator
from src.preprocessing.pii_redactor import PIIRedactor

DOCS = Path(__file__).resolve().parent.parent / "docs"


def _processor() -> DocumentProcessor:
    return DocumentProcessor(
        PIIRedactor(), Deduplicator(), DocumentChunker(chunk_size=512, overlap=64), PreprocessingSink()
    )


def test_hr_samples_pii_redacted_and_dedup():
    proc = _processor()
    files = sorted((DOCS / "samples_hr").glob("*.txt"))  # original раніше за copy
    stats = [proc.process_file(f, "hr", ChunkStrategy.RECURSIVE) for f in files]

    assert sum(s.chunks_produced for s in stats) > 0
    assert any(s.pii_found > 0 for s in stats)          # PII знайдено
    assert any(s.duplicate_skipped for s in stats)      # копія відпустки відловлена

    joined = " ".join(text for text, _ in proc.sink.items)
    assert "@company.ua" not in joined                  # email знеособлено
    assert "+380501234567" not in joined                # телефон знеособлено
    assert "[EMAIL]" in joined and "[PHONE]" in joined


def test_all_departments_load_and_chunk():
    for folder, dept in [("samples_hr", "hr"), ("samples_legal", "legal"), ("samples_eng", "engineering")]:
        proc = _processor()
        files = [f for f in (DOCS / folder).glob("*") if f.suffix.lower() in {".txt", ".docx", ".pdf"}]
        assert files, f"no sample files in {folder}"
        total = sum(
            proc.process_file(f, dept, ChunkStrategy.RECURSIVE).chunks_produced for f in files
        )
        assert total > 0


def test_docx_sample_present_and_loads():
    docx = DOCS / "samples_eng" / "eng_onboarding.docx"
    assert docx.exists(), "запусти: python scripts/make_sample_docx.py"
    proc = _processor()
    stats = proc.process_file(docx, "engineering", ChunkStrategy.SEMANTIC)
    assert stats.chunks_produced > 0
    assert stats.error is None
