"""Golden-set оцінка: завантаження еталонів + метрики. # Lesson 9 — RAGAS-подібні метрики

Метрики (для одного питання):
  - fact_coverage  : частка очікуваних фактів, присутніх у відповіді (≈ answer correctness)
  - retrieval_hit  : чи потрапив очікуваний документ у джерела (≈ context recall)
Агрегати рахуються в скрипті run_golden_eval.py і логуються в MLflow.
"""
import json
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class GoldenCase:
    id: str
    question: str
    department: str
    expected_facts: list[str]
    expected_source: str = ""


def load_golden_set(path: str | Path) -> list[GoldenCase]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [
        GoldenCase(
            id=c["id"],
            question=c["question"],
            department=c.get("department", "general"),
            expected_facts=list(c.get("expected_facts", [])),
            expected_source=c.get("expected_source", ""),
        )
        for c in data
    ]


def _fact_present(answer_lc: str, fact: str) -> bool:
    f = fact.lower().strip()
    if not f:
        return True
    if f.isdigit():  # числові факти — по межі слова, щоб '5' не співпадало з '15'/'2025'
        return re.search(rf"(?<!\d){re.escape(f)}(?!\d)", answer_lc) is not None
    return f in answer_lc


def fact_coverage(answer: str, expected_facts: list[str]) -> float:
    """Частка очікуваних фактів, що зустрілися у відповіді (0.0-1.0)."""
    if not expected_facts:
        return 1.0
    a = answer.lower()
    hits = sum(1 for f in expected_facts if _fact_present(a, f))
    return hits / len(expected_facts)


def retrieval_hit(sources: list[dict], expected_source: str) -> bool:
    """Чи присутній очікуваний документ серед джерел (за підрядком імені файла)."""
    if not expected_source:
        return True
    exp = expected_source.lower()
    return any(exp in (s.get("source_file", "") or "").lower() for s in sources)
