"""Заповнення корпусу демо-документами (для відтворюваного запуску й golden-оцінки).
Індексує стандартні теки за відділами. Запуск:
    python scripts/seed_corpus.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import get_settings  # noqa: E402
from src.factory import build_ingest_processor  # noqa: E402
from src.preprocessing.chunker import ChunkStrategy  # noqa: E402

# (тека, відділ)
FOLDERS = [
    ("docs/samples_hr", "hr"),
    ("docs/samples_legal", "legal"),
    ("docs/samples_eng", "engineering"),
    ("docs/upload_demo", "finance"),
]
SUPPORTED = {".pdf", ".docx", ".txt"}


def main() -> None:
    s = get_settings()
    processor = build_ingest_processor(s)
    total_chunks = total_pii = total_dup = 0
    for folder, dept in FOLDERS:
        for f in sorted(Path(folder).rglob("*")):
            if f.suffix.lower() not in SUPPORTED:
                continue
            st = processor.process_file(f, dept, ChunkStrategy.RECURSIVE)
            total_chunks += st.chunks_produced
            total_pii += st.pii_found
            total_dup += int(st.duplicate_skipped)
            print(f"[{dept:11}] {f.name:32} chunks={st.chunks_produced} pii={st.pii_found} dup={st.duplicate_skipped}")
    print(f"\nSEEDED: chunks={total_chunks} pii={total_pii} duplicates={total_dup}")


if __name__ == "__main__":
    main()
