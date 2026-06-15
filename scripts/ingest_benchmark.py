"""Масштабне демо: завантажити зріз публічного бенчмарку HotpotQA (multi-hop) і
проіндексувати пасажі в окремий namespace 'benchmark'. Демонструє роботу на сотнях
документів і синергію з QueryAgent (multi-hop decomposition).

Опційний скрипт. Потрібен пакет `datasets` (HuggingFace) + мережа:
    pip install datasets
Запуск:
    python scripts/ingest_benchmark.py --limit 150
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import get_settings  # noqa: E402
from src.factory import build_ingest_processor  # noqa: E402
from src.preprocessing.chunker import ChunkStrategy  # noqa: E402

DEPARTMENT = "benchmark"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=150, help="скільки пасажів проіндексувати")
    args = ap.parse_args()

    try:
        from datasets import load_dataset  # ленивий: важка опційна залежність
    except ImportError:
        print("Потрібен пакет datasets:  pip install datasets")
        sys.exit(1)

    print("Завантаження HotpotQA (validation)…")
    ds = load_dataset("hotpot_qa", "distractor", split=f"validation[:{args.limit}]")

    processor = build_ingest_processor(get_settings())
    questions = []
    total_chunks = 0
    seen_titles: set[str] = set()
    for row in ds:
        # зберігаємо питання+відповідь як можливий benchmark golden set
        questions.append({"question": row["question"], "answer": row["answer"]})
        titles = row["context"]["title"]
        sentences = row["context"]["sentences"]
        for title, sents in zip(titles, sentences):
            if title in seen_titles:
                continue
            seen_titles.add(title)
            text = f"{title}\n\n" + " ".join(sents)
            with tempfile.NamedTemporaryFile("w", delete=False, suffix=".txt", encoding="utf-8") as tmp:
                tmp.write(text)
                tmp_path = tmp.name
            st = processor.process_file(tmp_path, DEPARTMENT, ChunkStrategy.RECURSIVE)
            Path(tmp_path).unlink(missing_ok=True)
            total_chunks += st.chunks_produced

    out = Path("data/benchmark_questions.json")
    out.write_text(json.dumps(questions, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nПроіндексовано пасажів (намеспейс '{DEPARTMENT}'): чанків={total_chunks}, "
          f"унікальних статей={len(seen_titles)}")
    print(f"Питання збережено: {out} ({len(questions)} шт.)")


if __name__ == "__main__":
    main()
