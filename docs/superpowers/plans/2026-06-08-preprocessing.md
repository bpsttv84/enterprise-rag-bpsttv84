# Preprocessing Phase — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Реализовать 4 автономных модуля preprocessing (pii_redactor, deduplicator, chunker, metadata) с unit-тестами через TDD.

**Architecture:** Каждый модуль — самостоятельный юнит с чистым публичным интерфейсом. Базовая реализация по курсовой спецификации + аддитивные швы (Protocol/callable) для будущих апгрейдов (Presidio, MinHash, token-aware). Импорты вида `from src.preprocessing.X import Y`; pytest c `pythonpath=["."]`.

**Tech Stack:** Python 3.11+, pytest, langchain-text-splitters (только для RECURSIVE), structlog, стандартные `re`/`hashlib`/`difflib`/`dataclasses`.

**Spec:** `docs/superpowers/specs/2026-06-08-preprocessing-design.md`

---

## File Structure

| Файл | Ответственность |
|------|-----------------|
| `requirements.txt` | Зависимости рантайма + dev |
| `pyproject.toml` | Конфиг pytest (`pythonpath=["."]`) |
| `src/__init__.py`, `src/preprocessing/__init__.py` | Пакеты |
| `src/preprocessing/metadata.py` | `ChunkMetadata` + `build_metadata` |
| `src/preprocessing/pii_redactor.py` | `PIIDetector`/`RegexPIIDetector`/`PIIRedactor` |
| `src/preprocessing/deduplicator.py` | `SimilarityStrategy`/`SequenceMatcherStrategy`/`Deduplicator` |
| `src/preprocessing/chunker.py` | `ChunkStrategy`/`DocumentChunker` |
| `tests/preprocessing/test_*.py` | Зеркальные unit-тесты |

Порядок реализации: **Task 0 (env) → metadata → pii_redactor → deduplicator → chunker**
(от простого к сложному, метаданные без зависимостей).

---

## Task 0: Окружение и каркас

**Files:**
- Create: `requirements.txt`, `pyproject.toml`, `src/__init__.py`, `src/preprocessing/__init__.py`, `tests/__init__.py`, `tests/preprocessing/__init__.py`

> Корневой `F:\_r_d\.venv` сломан (его python.exe указывает на несуществующий путь). Создаём локальный `impl/.venv`. Все команды — из каталога `impl/`.

- [ ] **Step 1: Найти рабочий Python 3.11+**

Run: `py -3 --version`
Expected: что-то вроде `Python 3.12.x`. Если команда не найдена — установить:
`winget install --id Python.Python.3.12 -e --accept-package-agreements --accept-source-agreements`, затем снова `py -3 --version`.

- [ ] **Step 2: Создать venv и поставить зависимости**

Run:
```
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install pytest langchain-text-splitters structlog
```
Expected: `Successfully installed ... pytest ... langchain-text-splitters ... structlog ...`

- [ ] **Step 3: Создать `requirements.txt`**

```
# runtime
langchain-text-splitters>=0.2
structlog>=24.1
# dev
pytest>=8.0
```

- [ ] **Step 4: Создать `pyproject.toml`**

```toml
[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]
addopts = "-v"
```

- [ ] **Step 5: Создать пакеты (пустые `__init__.py`)**

Создать пустые файлы: `src/__init__.py`, `src/preprocessing/__init__.py`, `tests/__init__.py`, `tests/preprocessing/__init__.py`

- [ ] **Step 6: Проверить, что pytest запускается**

Run: `.\.venv\Scripts\python.exe -m pytest -q`
Expected: `no tests ran` (exit code 5) — это нормально, тестов ещё нет.

- [ ] **Step 7: Commit**

```
git add -A
git commit -m "chore: preprocessing env + project scaffold"
```

---

## Task 1: `metadata.py`

**Files:**
- Create: `src/preprocessing/metadata.py`
- Test: `tests/preprocessing/test_metadata.py`

- [ ] **Step 1: Написать падающий тест**

`tests/preprocessing/test_metadata.py`:
```python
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
```

- [ ] **Step 2: Запустить тест — убедиться, что падает**

Run: `.\.venv\Scripts\python.exe -m pytest tests/preprocessing/test_metadata.py -v`
Expected: FAIL (`ModuleNotFoundError: src.preprocessing.metadata`)

- [ ] **Step 3: Минимальная реализация**

`src/preprocessing/metadata.py`:
```python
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
```

- [ ] **Step 4: Запустить — убедиться, что проходит**

Run: `.\.venv\Scripts\python.exe -m pytest tests/preprocessing/test_metadata.py -v`
Expected: 2 passed

- [ ] **Step 5: Commit**

```
git add src/preprocessing/metadata.py tests/preprocessing/test_metadata.py
git commit -m "feat(preprocessing): ChunkMetadata + build_metadata"
```

---

## Task 2: `pii_redactor.py`

**Files:**
- Create: `src/preprocessing/pii_redactor.py`
- Test: `tests/preprocessing/test_pii_redactor.py`

**Порядок паттернов (фиксирован, чтобы избежать частичных совпадений):**
email → IP → SSN → IBAN → card → phone → tax_id → passport.

- [ ] **Step 1: Написать падающий тест (≥8 паттернов + счётчик + чистый текст)**

`tests/preprocessing/test_pii_redactor.py`:
```python
import pytest
from src.preprocessing.pii_redactor import PIIRedactor


@pytest.fixture
def redactor():
    return PIIRedactor()


def test_email(redactor):
    out, n = redactor.redact("пишіть на ivan.petrov@company.ua будь ласка")
    assert "[EMAIL]" in out
    assert "ivan.petrov@company.ua" not in out
    assert n == 1


def test_phone_ua(redactor):
    out, n = redactor.redact("телефон +380991234567")
    assert "[PHONE]" in out and n == 1


def test_ssn(redactor):
    out, n = redactor.redact("SSN 123-45-6789")
    assert "[SSN]" in out and n == 1


def test_credit_card(redactor):
    out, n = redactor.redact("картка 4111 1111 1111 1111")
    assert "[CARD]" in out and n == 1


def test_tax_id_rnokpp(redactor):
    out, n = redactor.redact("РНОКПП 1234567890 у договорі")
    assert "[TAX_ID]" in out and n == 1


def test_passport_ua(redactor):
    out, n = redactor.redact("паспорт АБ123456 виданий")
    assert "[PASSPORT]" in out and n == 1


def test_ip(redactor):
    out, n = redactor.redact("сервер 192.168.0.1 недоступний")
    assert "[IP]" in out and n == 1


def test_iban_ua(redactor):
    out, n = redactor.redact("рахунок UA213223130000026007233566001 активний")
    assert "[IBAN]" in out and n == 1


def test_counts_multiple(redactor):
    out, n = redactor.redact("a@b.ua і c@d.ua")
    assert n == 2 and out.count("[EMAIL]") == 2


def test_clean_text_untouched(redactor):
    text = "Звичайний текст без персональних даних."
    out, n = redactor.redact(text)
    assert out == text and n == 0


def test_empty(redactor):
    assert redactor.redact("") == ("", 0)
```

- [ ] **Step 2: Запустить — убедиться, что падает**

Run: `.\.venv\Scripts\python.exe -m pytest tests/preprocessing/test_pii_redactor.py -v`
Expected: FAIL (`ModuleNotFoundError`)

- [ ] **Step 3: Реализация**

`src/preprocessing/pii_redactor.py`:
```python
"""PII redaction. # Lesson 3 — PII Redaction pattern"""
import re
from typing import Protocol

# (regex, placeholder) — ПОРЯДОК ВАЖЕН: структурные/длинные раньше коротких числовых
_PATTERNS: list[tuple[str, str]] = [
    (r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[EMAIL]"),
    (r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "[IP]"),
    (r"\b\d{3}-\d{2}-\d{4}\b", "[SSN]"),
    (r"\bUA\d{27}\b", "[IBAN]"),
    (r"\b\d{4}[ -]?\d{4}[ -]?\d{4}[ -]?\d{4}\b", "[CARD]"),
    (r"\+?380\d{9}\b", "[PHONE]"),
    (r"\b\d{10}\b", "[TAX_ID]"),
    (r"\b[A-ZА-ЯІЇЄҐ]{2}\d{6}\b", "[PASSPORT]"),
]


class PIIDetector(Protocol):
    """Шов: любая реализация знеособлення. Будущий PresidioPIIDetector реализует тот же метод."""
    def redact(self, text: str) -> tuple[str, int]: ...


class RegexPIIDetector:
    """Дефолтная regex-реализация с 8 паттернами."""

    def __init__(self, patterns: list[tuple[str, str]] | None = None) -> None:
        src = patterns if patterns is not None else _PATTERNS
        self._compiled = [(re.compile(p), ph) for p, ph in src]

    def redact(self, text: str) -> tuple[str, int]:
        count = 0
        for rx, placeholder in self._compiled:
            text, n = rx.subn(placeholder, text)
            count += n
        return text, count


class PIIRedactor:
    """Публичный фасад знеособлення."""

    def __init__(self, detector: PIIDetector | None = None) -> None:
        self._detector = detector or RegexPIIDetector()

    def redact(self, text: str) -> tuple[str, int]:
        if not text:
            return "", 0
        return self._detector.redact(text)
```

- [ ] **Step 4: Запустить — убедиться, что проходит**

Run: `.\.venv\Scripts\python.exe -m pytest tests/preprocessing/test_pii_redactor.py -v`
Expected: 11 passed. Если `test_tax_id_rnokpp` или `test_phone_ua` конфликтуют — проверить, что телефонный пример начинается с `+380`/`380` (а tax_id-пример `1234567890` не начинается с `380`).

- [ ] **Step 5: Commit**

```
git add src/preprocessing/pii_redactor.py tests/preprocessing/test_pii_redactor.py
git commit -m "feat(preprocessing): PIIRedactor with 8 regex patterns + pluggable detector"
```

---

## Task 3: `deduplicator.py`

**Files:**
- Create: `src/preprocessing/deduplicator.py`
- Test: `tests/preprocessing/test_deduplicator.py`

- [ ] **Step 1: Написать падающий тест**

`tests/preprocessing/test_deduplicator.py`:
```python
import pytest
from src.preprocessing.deduplicator import Deduplicator


@pytest.fixture
def dedup():
    return Deduplicator()


def test_exact_hash_ignores_case_and_whitespace(dedup):
    assert dedup.exact_hash("Hello   World") == dedup.exact_hash("hello world")


def test_exact_hash_differs_for_different_text(dedup):
    assert dedup.exact_hash("foo") != dedup.exact_hash("bar")


def test_is_duplicate(dedup):
    seen = {dedup.exact_hash("Договір №1")}
    assert dedup.is_duplicate("договір №1", seen) is True
    assert dedup.is_duplicate("Договір №2", seen) is False


def test_fuzzy_near_duplicate_above_threshold(dedup):
    a = "Цей документ описує політику компанії щодо відпусток."
    b = "Цей документ описує політику компанії щодо відпусток!"
    assert dedup.fuzzy_similarity(a, b) >= dedup.FUZZY_THRESHOLD


def test_fuzzy_different_below_threshold(dedup):
    assert dedup.fuzzy_similarity("кіт сидить на даху", "квартальний фінансовий звіт") < dedup.FUZZY_THRESHOLD


def test_fuzzy_empty_pair(dedup):
    assert dedup.fuzzy_similarity("", "") == 1.0
    assert dedup.fuzzy_similarity("щось", "") == 0.0
```

- [ ] **Step 2: Запустить — убедиться, что падает**

Run: `.\.venv\Scripts\python.exe -m pytest tests/preprocessing/test_deduplicator.py -v`
Expected: FAIL (`ModuleNotFoundError`)

- [ ] **Step 3: Реализация**

`src/preprocessing/deduplicator.py`:
```python
"""Deduplication. # Lesson 3 — Deduplication: exact + fuzzy"""
import hashlib
import re
from difflib import SequenceMatcher
from typing import Protocol


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


class SimilarityStrategy(Protocol):
    """Шов: способ оценки похожести. Будущий MinHash/LSH реализует тот же метод."""
    def similarity(self, a: str, b: str) -> float: ...


class SequenceMatcherStrategy:
    def similarity(self, a: str, b: str) -> float:
        return SequenceMatcher(None, a, b).ratio()


class Deduplicator:
    FUZZY_THRESHOLD: float = 0.85

    def __init__(self, strategy: SimilarityStrategy | None = None) -> None:
        self._strategy = strategy or SequenceMatcherStrategy()

    def exact_hash(self, text: str) -> str:
        return hashlib.sha256(_normalize(text).encode("utf-8")).hexdigest()

    def is_duplicate(self, text: str, seen_hashes: set[str]) -> bool:
        return self.exact_hash(text) in seen_hashes

    def fuzzy_similarity(self, a: str, b: str) -> float:
        if a == "" and b == "":
            return 1.0
        if a == "" or b == "":
            return 0.0
        return self._strategy.similarity(_normalize(a), _normalize(b))
```

- [ ] **Step 4: Запустить — убедиться, что проходит**

Run: `.\.venv\Scripts\python.exe -m pytest tests/preprocessing/test_deduplicator.py -v`
Expected: 6 passed

- [ ] **Step 5: Commit**

```
git add src/preprocessing/deduplicator.py tests/preprocessing/test_deduplicator.py
git commit -m "feat(preprocessing): Deduplicator (exact SHA-256 + fuzzy) with pluggable strategy"
```

---

## Task 4: `chunker.py`

**Files:**
- Create: `src/preprocessing/chunker.py`
- Test: `tests/preprocessing/test_chunker.py`

- [ ] **Step 1: Написать падающий тест (3 стратегии + overlap + edge + length_function)**

`tests/preprocessing/test_chunker.py`:
```python
import pytest
from src.preprocessing.chunker import DocumentChunker, ChunkStrategy


def test_fixed_overlap():
    chunker = DocumentChunker(chunk_size=100, overlap=20)
    text = "x" * 250
    chunks = chunker.chunk(text, ChunkStrategy.FIXED)
    # шаг = 100 - 20 = 80 → старты 0,80,160,240 → 4 чанка
    assert len(chunks) == 4
    assert chunks[0] == "x" * 100
    # перекрытие: последние 20 симв. чанка 0 == первые 20 симв. чанка 1
    assert chunks[0][-20:] == chunks[1][:20]


def test_recursive_respects_size():
    chunker = DocumentChunker(chunk_size=50, overlap=10)
    text = "Перше речення. " * 30
    chunks = chunker.chunk(text, ChunkStrategy.RECURSIVE)
    assert len(chunks) > 1
    assert all(len(c) <= 60 for c in chunks)  # допуск к границам слов


def test_semantic_merges_small_paragraphs():
    chunker = DocumentChunker(chunk_size=100, overlap=0)
    text = "абзац один.\n\nабзац два.\n\nабзац три."
    chunks = chunker.chunk(text, ChunkStrategy.SEMANTIC)
    # три коротких абзаца сливаются в один чанк (< chunk_size)
    assert len(chunks) == 1
    assert "абзац один." in chunks[0] and "абзац три." in chunks[0]


def test_semantic_oversized_paragraph_stays_whole():
    chunker = DocumentChunker(chunk_size=10, overlap=0)
    big = "це дуже довгий абзац більший за ліміт"
    chunks = chunker.chunk(big, ChunkStrategy.SEMANTIC)
    assert chunks == [big]  # не дробится


def test_empty_returns_empty():
    chunker = DocumentChunker()
    assert chunker.chunk("", ChunkStrategy.FIXED) == []


def test_unknown_strategy_raises():
    chunker = DocumentChunker()
    with pytest.raises(ValueError):
        chunker.chunk("текст", "bogus")


def test_length_function_is_used_in_semantic():
    # длина в СЛОВАХ: лимит 3 слова на чанк
    chunker = DocumentChunker(chunk_size=3, overlap=0, length_function=lambda s: len(s.split()))
    text = "один два\n\nтри чотири\n\nп'ять шість"
    chunks = chunker.chunk(text, ChunkStrategy.SEMANTIC)
    # каждый абзац = 2 слова; два абзаца = 4 слова > 3 → не сливаются
    assert len(chunks) == 3
```

- [ ] **Step 2: Запустить — убедиться, что падает**

Run: `.\.venv\Scripts\python.exe -m pytest tests/preprocessing/test_chunker.py -v`
Expected: FAIL (`ModuleNotFoundError`)

- [ ] **Step 3: Реализация**

`src/preprocessing/chunker.py`:
```python
"""Chunking strategies. # Lesson 3 — Chunking strategies"""
from enum import Enum
from typing import Callable

from langchain_text_splitters import RecursiveCharacterTextSplitter


class ChunkStrategy(Enum):
    FIXED = "fixed"
    RECURSIVE = "recursive"
    SEMANTIC = "semantic"


class DocumentChunker:
    def __init__(
        self,
        chunk_size: int = 512,
        overlap: int = 64,
        length_function: Callable[[str], int] = len,
    ) -> None:
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.length_function = length_function

    def chunk(self, text: str, strategy: ChunkStrategy) -> list[str]:
        if not text:
            return []
        if strategy == ChunkStrategy.FIXED:
            return self._fixed(text)
        if strategy == ChunkStrategy.RECURSIVE:
            return self._recursive(text)
        if strategy == ChunkStrategy.SEMANTIC:
            return self._semantic(text)
        raise ValueError(f"Unknown chunk strategy: {strategy!r}")

    def _fixed(self, text: str) -> list[str]:
        # Скользящее окно по символам (единица по умолчанию)
        step = max(1, self.chunk_size - self.overlap)
        chunks: list[str] = []
        start = 0
        n = len(text)
        while start < n:
            chunks.append(text[start : start + self.chunk_size])
            start += step
        return chunks

    def _recursive(self, text: str) -> list[str]:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.overlap,
            length_function=self.length_function,
        )
        return splitter.split_text(text)

    def _semantic(self, text: str) -> list[str]:
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        chunks: list[str] = []
        current = ""
        for para in paragraphs:
            if not current:
                current = para
                continue
            merged = f"{current}\n{para}"
            if self.length_function(merged) <= self.chunk_size:
                current = merged
            else:
                chunks.append(current)
                current = para
        if current:
            chunks.append(current)
        return chunks
```

- [ ] **Step 4: Запустить — убедиться, что проходит**

Run: `.\.venv\Scripts\python.exe -m pytest tests/preprocessing/test_chunker.py -v`
Expected: 7 passed

- [ ] **Step 5: Commit**

```
git add src/preprocessing/chunker.py tests/preprocessing/test_chunker.py
git commit -m "feat(preprocessing): DocumentChunker with FIXED/RECURSIVE/SEMANTIC + pluggable length_function"
```

---

## Task 5: Финальная проверка фазы

- [ ] **Step 1: Прогнать весь набор тестов**

Run: `.\.venv\Scripts\python.exe -m pytest tests/preprocessing -v`
Expected: 26 passed (2 metadata + 11 pii + 6 dedup + 7 chunker)

- [ ] **Step 2: Обновить статус в `impl/README.md`** — отметить `[x] Фаза: preprocessing`.

- [ ] **Step 3: Commit**

```
git add README.md
git commit -m "docs: mark preprocessing phase complete"
```

---

## Self-Review (выполнено при написании плана)

- **Покрытие спека:** pii_redactor ✅ (Task 2), deduplicator ✅ (Task 3), chunker 3 стратегии ✅ (Task 4), metadata ✅ (Task 1), швы PIIDetector/SimilarityStrategy/length_function ✅, тесты ≥8 PII ✅, env-подготовка ✅ (Task 0).
- **Плейсхолдеры:** нет TBD/TODO; в каждом code-шаге полный код.
- **Согласованность типов:** `redact()->tuple[str,int]`, `chunk(text,strategy)->list[str]`, `exact_hash/is_duplicate/fuzzy_similarity`, `build_metadata(...)->ChunkMetadata` — имена и сигнатуры совпадают между задачами и тестами.
- **Известный нюанс:** `length_function` в FIXED не применяется (символьное окно) — задокументировано в спеке как ограничение/будущий апгрейд; в RECURSIVE и SEMANTIC применяется.
