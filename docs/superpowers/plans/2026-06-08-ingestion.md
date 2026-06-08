# Ingestion Phase Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Реализовать «вход» RAG pipeline — загрузка PDF/DOCX/TXT в текст и прогон через готовый preprocessing (PII → dedup → chunking → metadata) с отдачей результата в сменный приёмник `ChunkSink`.

**Architecture:** Чистые функции-загрузчики (`loader.py`) → оркестратор (`DocumentProcessor`) выполняет `load → redact → dedup(doc-level) → chunk → build_metadata → sink.consume()`. Приёмник за интерфейсом `ChunkSink` (Protocol); сейчас `PreprocessingSink` копит чанки, в Фазе 3 его заменит `QdrantIndexSink`. CLI-скрипт `ingest_sample_docs.py` обходит каталог и печатает сводку. watcher отложен до Фазы 3.

**Tech Stack:** Python 3.13, pdfplumber, python-docx, tqdm, structlog; тесты — pytest (+ fpdf2 для генерации PDF-фикстур). Источник истины: `docs/superpowers/specs/2026-06-08-ingestion-design.md`.

---

## Environment Notes

- Рабочий каталог: `H:\_r_d\Proektnaya\enterprise-rag-study\impl`. Виртуальное окружение: `impl/.venv` (Python 3.13). Перед работой активировать: PowerShell `./.venv/Scripts/Activate.ps1` (или вызывать `./.venv/Scripts/python.exe`, `./.venv/Scripts/pytest.exe`).
- Git только что установлен в системе; в репозитории настроена identity (`rgclaudecode`). Если в новой оболочке `git` не находится в PATH — перезапустить терминал/VSCode либо использовать полный путь `"C:\Program Files\Git\cmd\git.exe"`.
- Все команды pytest запускать из каталога `impl/` (там `pyproject.toml` с `pythonpath=["."]`).

---

## File Structure

| Файл | Ответственность |
|------|-----------------|
| `src/ingestion/__init__.py` | Маркер пакета |
| `src/ingestion/loader.py` | Загрузчики `load_txt/load_pdf/load_docx` + диспетчер `load_file` |
| `src/ingestion/sink.py` | `ChunkSink` (Protocol) + `PreprocessingSink` (заглушка-накопитель) |
| `src/ingestion/orchestrator.py` | `IngestStats` (dataclass) + `DocumentProcessor` (оркестрация) |
| `scripts/ingest_sample_docs.py` | CLI: обход каталога + сводка |
| `tests/ingestion/__init__.py` | Маркер пакета тестов |
| `tests/ingestion/conftest.py` | Фикстуры-фабрики `make_docx`, `make_pdf` |
| `tests/ingestion/test_loader.py` | Тесты загрузчиков |
| `tests/ingestion/test_sink.py` | Тесты приёмника |
| `tests/ingestion/test_orchestrator.py` | Тесты оркестратора |
| `tests/ingestion/test_ingest_script.py` | Тесты функции `run()` скрипта |
| `docs/samples/*.txt` | Демо-документы для ручного прогона |

---

## Task 1: Зависимости и каркас пакетов

**Files:**
- Modify: `requirements.txt`
- Create: `src/ingestion/__init__.py`, `tests/ingestion/__init__.py`

- [ ] **Step 1: Обновить `requirements.txt`**

Заменить содержимое файла на:

```
# runtime
langchain-text-splitters>=1.0
structlog>=24.1
pdfplumber>=0.11
python-docx>=1.1
tqdm>=4.66
# dev
pytest>=8.0
fpdf2>=2.7
```

- [ ] **Step 2: Установить зависимости в venv**

Run (из `impl/`, при активном `.venv`):
```
pip install -r requirements.txt
```
Expected: установлены `pdfplumber`, `python-docx`, `tqdm`, `fpdf2` (и их зависимости) без ошибок.

- [ ] **Step 3: Создать пустые `__init__.py` пакетов**

Создать `src/ingestion/__init__.py` с содержимым:
```python
```
(пустой файл)

Создать `tests/ingestion/__init__.py` с содержимым:
```python
```
(пустой файл)

- [ ] **Step 4: Проверить, что текущие тесты не сломаны**

Run: `pytest -q`
Expected: PASS — прежние 26 тестов preprocessing зелёные, новых тестов пока нет.

- [ ] **Step 5: Commit**

```bash
git add requirements.txt src/ingestion/__init__.py tests/ingestion/__init__.py
git commit -m "chore(ingestion): deps (pdfplumber/python-docx/tqdm/fpdf2) + package scaffolding"
```

---

## Task 2: Фикстуры тестов (conftest)

**Files:**
- Create: `tests/ingestion/conftest.py`

- [ ] **Step 1: Написать фикстуры-фабрики**

Создать `tests/ingestion/conftest.py`:
```python
"""Фикстуры-фабрики для генерации тестовых документов."""
import pytest
from docx import Document
from fpdf import FPDF


@pytest.fixture
def make_docx(tmp_path):
    """Создаёт .docx из списка абзацев, возвращает путь."""

    def _make(name: str, paragraphs: list[str]):
        path = tmp_path / name
        doc = Document()
        for para in paragraphs:
            doc.add_paragraph(para)
        doc.save(str(path))
        return path

    return _make


@pytest.fixture
def make_pdf(tmp_path):
    """Создаёт одностраничный .pdf с текстом, возвращает путь."""

    def _make(name: str, text: str):
        path = tmp_path / name
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("helvetica", size=12)
        pdf.multi_cell(0, 10, text)  # позиционный аргумент — стабилен между версиями fpdf2
        pdf.output(str(path))
        return path

    return _make
```

- [ ] **Step 2: Проверить, что conftest импортируется**

Run: `pytest tests/ingestion/ -q`
Expected: "no tests ran" (или collected 0) без ошибок импорта `docx`/`fpdf`.

- [ ] **Step 3: Commit**

```bash
git add tests/ingestion/conftest.py
git commit -m "test(ingestion): docx/pdf fixture factories"
```

---

## Task 3: `loader.load_txt`

**Files:**
- Create: `src/ingestion/loader.py`
- Test: `tests/ingestion/test_loader.py`

- [ ] **Step 1: Написать падающий тест**

Создать `tests/ingestion/test_loader.py`:
```python
from src.ingestion.loader import load_txt


def test_load_txt_reads_utf8(tmp_path):
    path = tmp_path / "doc.txt"
    path.write_text("Привіт, світ", encoding="utf-8")
    assert load_txt(path) == "Привіт, світ"


def test_load_txt_missing_file_returns_empty(tmp_path):
    assert load_txt(tmp_path / "nope.txt") == ""
```

- [ ] **Step 2: Запустить — убедиться, что падает**

Run: `pytest tests/ingestion/test_loader.py -v`
Expected: FAIL — `ModuleNotFoundError: src.ingestion.loader` / `cannot import name 'load_txt'`.

- [ ] **Step 3: Минимальная реализация**

Создать `src/ingestion/loader.py`:
```python
"""Document loaders. # Lesson 2 — Document loading pipeline"""
from pathlib import Path

import structlog

log = structlog.get_logger()


def load_txt(path: Path) -> str:
    """Прочитать .txt в utf-8. Ошибка чтения → лог + пустая строка."""
    try:
        return Path(path).read_text(encoding="utf-8")
    except Exception as exc:  # noqa: BLE001 — любой сбой чтения трактуем как «пропустить»
        log.warning("load_failed", path=str(path), error=str(exc))
        return ""
```

- [ ] **Step 4: Запустить — убедиться, что проходит**

Run: `pytest tests/ingestion/test_loader.py -v`
Expected: PASS (2 passed).

- [ ] **Step 5: Commit**

```bash
git add src/ingestion/loader.py tests/ingestion/test_loader.py
git commit -m "feat(ingestion): load_txt with safe error handling"
```

---

## Task 4: `loader.load_docx`

**Files:**
- Modify: `src/ingestion/loader.py`
- Test: `tests/ingestion/test_loader.py`

- [ ] **Step 1: Дописать падающий тест**

Добавить в `tests/ingestion/test_loader.py`:
```python
from src.ingestion.loader import load_docx


def test_load_docx_joins_paragraphs(make_docx):
    path = make_docx("doc.docx", ["Перший абзац", "Другий абзац"])
    text = load_docx(path)
    assert "Перший абзац" in text
    assert "Другий абзац" in text
    assert text == "Перший абзац\nДругий абзац"


def test_load_docx_corrupted_returns_empty(tmp_path):
    path = tmp_path / "broken.docx"
    path.write_bytes(b"not a real docx")
    assert load_docx(path) == ""
```

- [ ] **Step 2: Запустить — убедиться, что падает**

Run: `pytest tests/ingestion/test_loader.py -v -k docx`
Expected: FAIL — `cannot import name 'load_docx'`.

- [ ] **Step 3: Дописать реализацию**

Добавить в `src/ingestion/loader.py` (после `load_txt`, импорт — вверх файла):
```python
from docx import Document
```
```python
def load_docx(path: Path) -> str:
    """Прочитать .docx: абзацы через '\\n'. Повреждённый файл → лог + пустая строка."""
    try:
        doc = Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs)
    except Exception as exc:  # noqa: BLE001
        log.warning("load_failed", path=str(path), error=str(exc))
        return ""
```

- [ ] **Step 4: Запустить — убедиться, что проходит**

Run: `pytest tests/ingestion/test_loader.py -v -k docx`
Expected: PASS (2 passed).

- [ ] **Step 5: Commit**

```bash
git add src/ingestion/loader.py tests/ingestion/test_loader.py
git commit -m "feat(ingestion): load_docx (paragraphs joined, safe on corrupt)"
```

---

## Task 5: `loader.load_pdf`

**Files:**
- Modify: `src/ingestion/loader.py`
- Test: `tests/ingestion/test_loader.py`

- [ ] **Step 1: Дописать падающий тест**

Добавить в `tests/ingestion/test_loader.py`:
```python
from src.ingestion.loader import load_pdf


def test_load_pdf_extracts_text(make_pdf):
    path = make_pdf("doc.pdf", "HelloRAG keyword")
    text = load_pdf(path)
    # извлечение PDF может менять пробелы/переносы — проверяем наличие токена
    assert "HelloRAG" in text.replace(" ", "")


def test_load_pdf_corrupted_returns_empty(tmp_path):
    path = tmp_path / "broken.pdf"
    path.write_bytes(b"%PDF-not-really")
    assert load_pdf(path) == ""
```

- [ ] **Step 2: Запустить — убедиться, что падает**

Run: `pytest tests/ingestion/test_loader.py -v -k pdf`
Expected: FAIL — `cannot import name 'load_pdf'`.

- [ ] **Step 3: Дописать реализацию**

Добавить в `src/ingestion/loader.py` (импорт — вверх файла):
```python
import pdfplumber
```
```python
def load_pdf(path: Path) -> str:
    """Прочитать .pdf: текст страниц через '\\n'. Повреждённый файл → лог + пустая строка."""
    try:
        pages: list[str] = []
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                pages.append(page.extract_text() or "")
        return "\n".join(pages)
    except Exception as exc:  # noqa: BLE001
        log.warning("load_failed", path=str(path), error=str(exc))
        return ""
```

- [ ] **Step 4: Запустить — убедиться, что проходит**

Run: `pytest tests/ingestion/test_loader.py -v -k pdf`
Expected: PASS (2 passed).

- [ ] **Step 5: Commit**

```bash
git add src/ingestion/loader.py tests/ingestion/test_loader.py
git commit -m "feat(ingestion): load_pdf via pdfplumber (safe on corrupt)"
```

---

## Task 6: `loader.load_file` (диспетчер)

**Files:**
- Modify: `src/ingestion/loader.py`
- Test: `tests/ingestion/test_loader.py`

- [ ] **Step 1: Дописать падающий тест**

Добавить в `tests/ingestion/test_loader.py`:
```python
import pytest

from src.ingestion.loader import load_file


def test_load_file_dispatches_by_extension(tmp_path, make_docx):
    txt = tmp_path / "a.txt"
    txt.write_text("plain text", encoding="utf-8")
    assert load_file(txt) == "plain text"

    docx = make_docx("b.docx", ["docx body"])
    assert "docx body" in load_file(docx)


def test_load_file_is_case_insensitive(tmp_path):
    txt = tmp_path / "UP.TXT"
    txt.write_text("x", encoding="utf-8")
    assert load_file(txt) == "x"


def test_load_file_unknown_extension_raises(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("a,b", encoding="utf-8")
    with pytest.raises(ValueError):
        load_file(path)
```

- [ ] **Step 2: Запустить — убедиться, что падает**

Run: `pytest tests/ingestion/test_loader.py -v -k load_file`
Expected: FAIL — `cannot import name 'load_file'`.

- [ ] **Step 3: Дописать реализацию**

Добавить в конец `src/ingestion/loader.py`:
```python
_LOADERS = {".txt": load_txt, ".pdf": load_pdf, ".docx": load_docx}


def load_file(path: Path) -> str:
    """Диспетчер по расширению. Неизвестное расширение → ValueError."""
    path = Path(path)
    loader = _LOADERS.get(path.suffix.lower())
    if loader is None:
        raise ValueError(f"Unsupported file type: {path.suffix!r}")
    return loader(path)
```

- [ ] **Step 4: Запустить — убедиться, что проходит**

Run: `pytest tests/ingestion/test_loader.py -v`
Expected: PASS (все тесты loader зелёные).

- [ ] **Step 5: Commit**

```bash
git add src/ingestion/loader.py tests/ingestion/test_loader.py
git commit -m "feat(ingestion): load_file dispatcher by extension"
```

---

## Task 7: `sink.py` (ChunkSink + PreprocessingSink)

**Files:**
- Create: `src/ingestion/sink.py`
- Test: `tests/ingestion/test_sink.py`

- [ ] **Step 1: Написать падающий тест**

Создать `tests/ingestion/test_sink.py`:
```python
from src.ingestion.sink import PreprocessingSink
from src.preprocessing.metadata import build_metadata


def test_preprocessing_sink_accumulates_in_order():
    sink = PreprocessingSink()
    m0 = build_metadata("a.txt", "hr", 0, 2, "fixed", 0)
    m1 = build_metadata("a.txt", "hr", 1, 2, "fixed", 0)
    sink.consume("chunk-0", m0)
    sink.consume("chunk-1", m1)
    assert len(sink.items) == 2
    assert sink.items[0][0] == "chunk-0"
    assert sink.items[1][1].chunk_index == 1


def test_preprocessing_sink_starts_empty():
    assert PreprocessingSink().items == []
```

- [ ] **Step 2: Запустить — убедиться, что падает**

Run: `pytest tests/ingestion/test_sink.py -v`
Expected: FAIL — `cannot import name 'PreprocessingSink'`.

- [ ] **Step 3: Минимальная реализация**

Создать `src/ingestion/sink.py`:
```python
"""Chunk sinks — шов между ingestion и индексацией."""
from typing import Protocol

from src.preprocessing.metadata import ChunkMetadata


class ChunkSink(Protocol):
    """Приёмник готовых чанков. Реализации: PreprocessingSink (сейчас), QdrantIndexSink (Фаза 3)."""

    def consume(self, chunk_text: str, metadata: ChunkMetadata) -> None: ...


class PreprocessingSink:
    """Заглушка-приёмник: копит (текст, метаданные). В Фазе 3 заменяется QdrantIndexSink."""

    def __init__(self) -> None:
        self.items: list[tuple[str, ChunkMetadata]] = []

    def consume(self, chunk_text: str, metadata: ChunkMetadata) -> None:
        self.items.append((chunk_text, metadata))
```

- [ ] **Step 4: Запустить — убедиться, что проходит**

Run: `pytest tests/ingestion/test_sink.py -v`
Expected: PASS (2 passed).

- [ ] **Step 5: Commit**

```bash
git add src/ingestion/sink.py tests/ingestion/test_sink.py
git commit -m "feat(ingestion): ChunkSink protocol + PreprocessingSink"
```

---

## Task 8: `orchestrator.py` (IngestStats + DocumentProcessor)

**Files:**
- Create: `src/ingestion/orchestrator.py`
- Test: `tests/ingestion/test_orchestrator.py`

- [ ] **Step 1: Написать падающий тест (happy path + char_count)**

Создать `tests/ingestion/test_orchestrator.py`:
```python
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
    # метаданные заполнены связно
    first_text, first_meta = sink.items[0]
    assert first_meta.department == "hr"
    assert first_meta.strategy == "fixed"
    assert first_meta.total_chunks == stats.chunks_produced
    assert first_meta.char_count == len(first_text)
```

- [ ] **Step 2: Запустить — убедиться, что падает**

Run: `pytest tests/ingestion/test_orchestrator.py -v`
Expected: FAIL — `cannot import name 'DocumentProcessor'`.

- [ ] **Step 3: Минимальная реализация**

Создать `src/ingestion/orchestrator.py`:
```python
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
```

- [ ] **Step 4: Запустить — убедиться, что проходит**

Run: `pytest tests/ingestion/test_orchestrator.py -v`
Expected: PASS (1 passed).

- [ ] **Step 5: Дописать тесты (PII, дубликат, пустой/битый файл)**

Добавить в `tests/ingestion/test_orchestrator.py`:
```python
def test_process_file_counts_pii(tmp_path):
    path = tmp_path / "pii.txt"
    path.write_text("Звоніть +380501234567 або пишіть user@mail.com", encoding="utf-8")
    processor, sink = _make_processor()

    stats = processor.process_file(path, "hr", ChunkStrategy.RECURSIVE)

    assert stats.pii_found == 2  # phone + email
    # PII обезличен в сохранённых чанках
    joined = " ".join(t for t, _ in sink.items)
    assert "+380501234567" not in joined
    assert "[PHONE]" in joined


def test_process_file_skips_duplicate(tmp_path):
    p1 = tmp_path / "a.txt"
    p1.write_text("identical content here", encoding="utf-8")
    p2 = tmp_path / "b.txt"
    p2.write_text("identical content here", encoding="utf-8")
    seen: set[str] = set()
    proc1, _ = _make_processor(seen)
    proc1.process_file(p1, "hr", ChunkStrategy.FIXED)
    # второй процессор с тем же seen — имитация общего прогона
    proc2 = DocumentProcessor(
        redactor=PIIRedactor(),
        deduplicator=Deduplicator(),
        chunker=DocumentChunker(),
        sink=PreprocessingSink(),
        seen_hashes=seen,
    )

    stats = proc2.process_file(p2, "hr", ChunkStrategy.FIXED)

    assert stats.duplicate_skipped is True
    assert stats.chunks_produced == 0


def test_process_file_empty_or_unreadable(tmp_path):
    path = tmp_path / "empty.txt"
    path.write_text("", encoding="utf-8")
    processor, sink = _make_processor()

    stats = processor.process_file(path, "hr", ChunkStrategy.FIXED)

    assert stats.chunks_produced == 0
    assert stats.error == "empty or unreadable"
    assert sink.items == []
```

- [ ] **Step 6: Запустить — убедиться, что всё проходит**

Run: `pytest tests/ingestion/test_orchestrator.py -v`
Expected: PASS (4 passed).

- [ ] **Step 7: Commit**

```bash
git add src/ingestion/orchestrator.py tests/ingestion/test_orchestrator.py
git commit -m "feat(ingestion): DocumentProcessor (load->redact->dedup->chunk->sink) + IngestStats"
```

---

## Task 9: CLI-скрипт `ingest_sample_docs.py`

**Files:**
- Create: `scripts/ingest_sample_docs.py`
- Test: `tests/ingestion/test_ingest_script.py`

- [ ] **Step 1: Написать падающий тест функции `run()`**

Создать `tests/ingestion/test_ingest_script.py`:
```python
from pathlib import Path

from scripts.ingest_sample_docs import run
from src.preprocessing.chunker import ChunkStrategy


def test_run_processes_dir_and_skips_duplicates(tmp_path):
    (tmp_path / "a.txt").write_text("unique alpha content", encoding="utf-8")
    (tmp_path / "b.txt").write_text("unique beta content", encoding="utf-8")
    (tmp_path / "dup.txt").write_text("unique alpha content", encoding="utf-8")
    (tmp_path / "ignore.csv").write_text("x,y", encoding="utf-8")  # не поддерживается → пропуск

    results = run(tmp_path, "hr", ChunkStrategy.RECURSIVE)

    assert len(results) == 3  # csv отфильтрован, обработаны 3 .txt
    assert sum(1 for r in results if r.duplicate_skipped) == 1
    assert sum(r.chunks_produced for r in results) > 0


def test_run_missing_dir_returns_empty(tmp_path):
    assert run(tmp_path / "nope", "hr", ChunkStrategy.FIXED) == []
```

- [ ] **Step 2: Запустить — убедиться, что падает**

Run: `pytest tests/ingestion/test_ingest_script.py -v`
Expected: FAIL — `ModuleNotFoundError: scripts.ingest_sample_docs`.

- [ ] **Step 3: Создать `scripts/__init__.py` если отсутствует**

Создать `scripts/__init__.py` с пустым содержимым (чтобы `from scripts.ingest_sample_docs import run` работал при `pythonpath=["."]`):
```python
```
(пустой файл)

- [ ] **Step 4: Реализовать скрипт**

Создать `scripts/ingest_sample_docs.py`:
```python
"""Batch-индексация документов. # Lesson 2 — ingest sample docs

Сейчас приёмник — PreprocessingSink (копит чанки + статистика).
В Фазе 3 заменяется на QdrantIndexSink (embed + upsert).
"""
import argparse
from pathlib import Path

import structlog
from tqdm import tqdm

from src.ingestion.orchestrator import DocumentProcessor, IngestStats
from src.ingestion.sink import PreprocessingSink
from src.preprocessing.chunker import ChunkStrategy, DocumentChunker
from src.preprocessing.deduplicator import Deduplicator
from src.preprocessing.pii_redactor import PIIRedactor

log = structlog.get_logger()

_SUPPORTED = {".pdf", ".docx", ".txt"}


def run(docs_dir: Path, department: str, strategy: ChunkStrategy) -> list[IngestStats]:
    """Обойти каталог и обработать поддерживаемые файлы общим DocumentProcessor."""
    docs_dir = Path(docs_dir)
    if not docs_dir.exists():
        log.warning("docs_dir_missing", path=str(docs_dir))
        return []

    processor = DocumentProcessor(
        redactor=PIIRedactor(),
        deduplicator=Deduplicator(),
        chunker=DocumentChunker(),
        sink=PreprocessingSink(),
        seen_hashes=set(),
    )
    files = [p for p in sorted(docs_dir.iterdir()) if p.suffix.lower() in _SUPPORTED]
    results: list[IngestStats] = []
    for path in tqdm(files, desc="Ingesting"):
        try:
            results.append(processor.process_file(path, department, strategy))
        except Exception as exc:  # noqa: BLE001 — один битый файл не валит прогон
            log.warning("process_failed", path=str(path), error=str(exc))
            results.append(IngestStats(source_file=str(path), error=str(exc)))
    return results


def _print_summary(results: list[IngestStats]) -> None:
    total_files = len(results)
    total_chunks = sum(r.chunks_produced for r in results)
    total_pii = sum(r.pii_found for r in results)
    duplicates = sum(1 for r in results if r.duplicate_skipped)
    errors = sum(1 for r in results if r.error)
    print("\n=== Ingestion summary ===")
    print(f"Файлов обработано : {total_files}")
    print(f"Чанков создано    : {total_chunks}")
    print(f"PII найдено        : {total_pii}")
    print(f"Дубликатов         : {duplicates}")
    print(f"Ошибок             : {errors}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Batch-индексация документов через preprocessing pipeline."
    )
    parser.add_argument("--department", default="general")
    parser.add_argument(
        "--strategy",
        default="recursive",
        choices=[s.value for s in ChunkStrategy],
    )
    parser.add_argument("--docs-dir", default="docs/samples")
    args = parser.parse_args()

    results = run(Path(args.docs_dir), args.department, ChunkStrategy(args.strategy))
    _print_summary(results)


if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Запустить — убедиться, что проходит**

Run: `pytest tests/ingestion/test_ingest_script.py -v`
Expected: PASS (2 passed).

- [ ] **Step 6: Commit**

```bash
git add scripts/__init__.py scripts/ingest_sample_docs.py tests/ingestion/test_ingest_script.py
git commit -m "feat(ingestion): batch ingest CLI (run + summary)"
```

---

## Task 10: Демо-документы и ручной прогон

**Files:**
- Create: `docs/samples/hr_policy.txt`, `docs/samples/eng_readme.txt`, `docs/samples/hr_policy_copy.txt`

- [ ] **Step 1: Создать демо-документы**

Создать `docs/samples/hr_policy.txt`:
```
Політика відпусток компанії.
Працівник має право на 24 календарні дні щорічної відпустки.
З питань звертайтесь: hr@company.com або +380501112233.
```

Создать `docs/samples/eng_readme.txt`:
```
Інженерна документація сервісу пошуку.
Сервіс індексує документи та відповідає на запити користувачів.
Контакт чергового інженера: oncall@company.com.
```

Создать `docs/samples/hr_policy_copy.txt` (точная копия первого — для демонстрации дедупликации):
```
Політика відпусток компанії.
Працівник має право на 24 календарні дні щорічної відпустки.
З питань звертайтесь: hr@company.com або +380501112233.
```

- [ ] **Step 2: Ручной прогон скрипта**

Run (из `impl/`): `python scripts/ingest_sample_docs.py --department hr --strategy recursive`
Expected: прогресс-бар + сводка, где `Файлов обработано: 3`, `Дубликатов: 1` (копия отсеяна), `PII найдено` ≥ 2 (email+phone, по разу на уникальный документ), `Ошибок: 0`.

- [ ] **Step 3: Commit**

```bash
git add docs/samples/hr_policy.txt docs/samples/eng_readme.txt docs/samples/hr_policy_copy.txt
git commit -m "docs(ingestion): sample documents for ingest demo (PII + duplicate)"
```

---

## Task 11: Финальная проверка и обновление статуса

**Files:**
- Modify: `docs/superpowers/specs/2026-06-08-ingestion-design.md`
- Modify: `../ROADMAP.md` (вне git-репозитория `impl/` — править, но не коммитить через git impl)

- [ ] **Step 1: Прогнать весь тест-сьют с покрытием по строкам**

Run: `pytest -v`
Expected: PASS — все тесты (26 preprocessing + новые ingestion) зелёные.

- [ ] **Step 2: Отметить статус фазы в спеке**

В `docs/superpowers/specs/2026-06-08-ingestion-design.md` в таблице §2 заменить значения «планируется» на «✅» для реализованных пунктов (loaders, ingest script). Строку про watcher оставить «отложен до Фазы 3».

- [ ] **Step 3: Обновить ROADMAP**

В `../ROADMAP.md` (`enterprise-rag-study/ROADMAP.md`) в таблице Трека A поменять статус Фазы 2 с «⬅️ в работе» на «✅ Готово (N тестов)», и пометить Фазу 3 как следующую. (Файл вне git-репозитория `impl/` — изменения сохраняются на диске, отдельным git-коммитом не требуются.)

- [ ] **Step 4: Commit (спек)**

```bash
git add docs/superpowers/specs/2026-06-08-ingestion-design.md
git commit -m "docs(ingestion): mark phase 2 implemented"
```

- [ ] **Step 5: Обновить лог сессии**

Дописать в `../_session-history/2026-06-08_session-01.md` краткий блок: «Фаза 2 (Ingestion) реализована — loaders + ChunkSink + DocumentProcessor + ingest script, N тестов зелёных; watcher отложен до Фазы 3». (Правило проекта про session-history.)

---

## Self-Review (выполнено при написании плана)

**Spec coverage** — каждый пункт спеки покрыт задачей:
- §5.1 loader (txt/pdf/docx/load_file, обработка ошибок) → Tasks 3–6.
- §5.2 sink (ChunkSink + PreprocessingSink) → Task 7.
- §5.3 orchestrator (IngestStats + DocumentProcessor, порядок redact→dedup→chunk) → Task 8.
- §5.4 CLI (`--department/--strategy/--docs-dir`, tqdm, сводка) → Task 9.
- §6 обработка ошибок (битый файл → "", per-file catch в скрипте, пустой каталог) → Tasks 3–6, 9.
- §7 тесты (loader/sink/orchestrator/script) → Tasks 3–9.
- §8 watcher отложен (документирован) → отражено в плане как вне объёма.
- §9 Docker positioning → информативная секция спеки, кода не требует.
- §10 зависимости → Task 1.

**Placeholder scan** — плейсхолдеров нет; в каждом шаге с кодом приведён полный код и команды с ожидаемым результатом.

**Type consistency** — сигнатуры сверены с фактическим кодом preprocessing: `PIIRedactor.redact -> (str,int)`, `Deduplicator.exact_hash(str)->str`, `DocumentChunker.chunk(text, ChunkStrategy)->list[str]`, `ChunkStrategy.value` ∈ {fixed,recursive,semantic}, `build_metadata(file_path, department, chunk_idx, total, strategy, pii_count, char_count)`. Имена `IngestStats`, `DocumentProcessor`, `ChunkSink`, `PreprocessingSink`, `run`, `load_file` согласованы между задачами.
