"""Пакетная индексация документов из папки. Запуск:
    python scripts/ingest_sample_docs.py docs/samples --department hr --strategy recursive
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import get_settings  # noqa: E402
from src.factory import build_ingest_processor  # noqa: E402
from src.preprocessing.chunker import ChunkStrategy  # noqa: E402

SUPPORTED = {".pdf", ".docx", ".txt"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="папка с документами")
    ap.add_argument("--department", default="general")
    ap.add_argument("--strategy", default="recursive", choices=[s.value for s in ChunkStrategy])
    args = ap.parse_args()

    processor = build_ingest_processor(get_settings())
    strategy = ChunkStrategy(args.strategy)
    files = [p for p in Path(args.folder).rglob("*") if p.suffix.lower() in SUPPORTED]

    total_chunks = total_pii = duplicates = 0
    for f in files:
        stats = processor.process_file(f, args.department, strategy)
        total_chunks += stats.chunks_produced
        total_pii += stats.pii_found
        duplicates += int(stats.duplicate_skipped)
        print(
            f"{f.name}: chunks={stats.chunks_produced} pii={stats.pii_found} "
            f"dup={stats.duplicate_skipped} err={stats.error}"
        )

    print(
        f"\nFILES={len(files)} CHUNKS={total_chunks} PII={total_pii} DUPLICATES={duplicates}"
    )


if __name__ == "__main__":
    main()
