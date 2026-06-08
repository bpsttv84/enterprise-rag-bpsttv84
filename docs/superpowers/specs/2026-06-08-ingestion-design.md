# Дизайн фазы Ingestion — учебный RAG

> Спецификация фазы ingestion дипломного RAG. Источник истины по требованиям —
> `../../../../agent_instruction.md` (ФАЗА 2) и `../../../../.cursorrules.md`.
> Предыдущая фаза: `2026-06-08-preprocessing-design.md`. Дата: 2026-06-08.

## 1. Цель и контекст

Ingestion — «вход» RAG pipeline: превратить файлы (PDF/DOCX/TXT) в текст и прогнать через
готовый preprocessing (PII → dedup → chunking → metadata), отдавая результат в сменный
приёмник `ChunkSink`. Код — в `impl/src/ingestion/`.

**Объём этой фазы (согласовано — вариант ①):**
- `loader.py` (загрузчики), `sink.py` (шов `ChunkSink` + заглушка `PreprocessingSink`),
  `orchestrator.py` (`DocumentProcessor` + `IngestStats`), `scripts/ingest_sample_docs.py`.
- **watcher.py — отложен до Фазы 3** (приедет вместе с реальным `QdrantIndexSink`).
  Его дизайн описан здесь как «путь развития» (см. §8).
- Подход — тот же, что в preprocessing: гибрид с интерфейсами (Protocol-швы, инъекция зависимостей).

## 2. Соответствие исходной архитектуре (ФАЗА 2)

| Требование (agent_instruction ФАЗА 2) | Реализация | Статус |
|---|---|---|
| `load_pdf(path)->str` через pdfplumber, конкатенация страниц | да | планируется |
| `load_docx(path)->str` через python-docx, абзацы через `\n` | да | планируется |
| `load_file(path)->str` — диспетчер по расширению | да (+ `.txt`) | планируется |
| Повреждённый файл → лог + пустая строка | да (structlog) | планируется |
| `scripts/ingest_sample_docs.py`: `--department`, `--strategy`, tqdm, статистика | да (+ `--docs-dir`) | планируется |
| `watcher.py` (watchdog) | **отложен до Фазы 3** | см. §8 |

**Аддитивно сверх инструкции:** `load_txt` (тесты/демо без бинарных фикстур);
шов `ChunkSink` + `PreprocessingSink` вместо прямого вызова embed/index (которых ещё нет).

## 3. Структура

```
impl/
├── src/ingestion/
│   ├── __init__.py
│   ├── loader.py          # load_pdf / load_docx / load_txt / load_file
│   ├── sink.py            # ChunkSink (Protocol) + PreprocessingSink
│   └── orchestrator.py    # DocumentProcessor + IngestStats
├── scripts/
│   └── ingest_sample_docs.py
├── tests/ingestion/
│   ├── __init__.py
│   ├── test_loader.py
│   ├── test_sink.py
│   └── test_orchestrator.py
└── docs/samples/          # демо-документы для прогона
```

## 4. Поток обработки

```
file (.pdf/.docx/.txt)
   │  loader.load_file()
   ▼
 raw text ─► redact PII ─► dedup-check (doc-level) ─► chunk ─► build_metadata ─► ChunkSink.consume()
```

Порядок `redact → dedup → chunk` взят из `agent_instruction.md` ФАЗА 3 (indexer:
«load → redact PII → check dedup → chunk → embed → upsert»), чтобы Фаза 3 подменила приёмник,
не меняя оркестрацию. Дедуп — **на уровне документа** (SHA-256 уже обезличенного текста),
общий `seen_hashes` на прогон.

## 5. Модули (контракты)

### 5.1 `loader.py` (`# Lesson 2 — Document loading pipeline`)
- `load_pdf(path: Path) -> str` — pdfplumber, текст страниц через `\n`.
- `load_docx(path: Path) -> str` — python-docx, абзацы через `\n`.
- `load_txt(path: Path) -> str` — чтение utf-8.
- `load_file(path: Path) -> str` — диспетчер по `path.suffix` (`.pdf`/`.docx`/`.txt`);
  неизвестное расширение → `ValueError`.
- Повреждённый/нечитаемый файл (исключение библиотеки) → лог через structlog + возврат `""`.

### 5.2 `sink.py`
- `class ChunkSink(Protocol)`: `consume(chunk_text: str, metadata: ChunkMetadata) -> None`.
- `class PreprocessingSink`: реализует `ChunkSink`; накапливает `list[tuple[str, ChunkMetadata]]`
  и даёт к ним доступ. Заглушка-приёмник; в Фазе 3 заменяется `QdrantIndexSink` (embed + upsert).

### 5.3 `orchestrator.py`
- `@dataclass IngestStats`: `source_file: str`, `chunks_produced: int`, `pii_found: int`,
  `duplicate_skipped: bool`, `error: str | None`.
- `class DocumentProcessor`:
  - `__init__(redactor, deduplicator, chunker, sink: ChunkSink, seen_hashes: set[str] | None = None)`
    — все зависимости инжектятся (тестируемость, единый стиль швов).
  - `process_file(path: Path, department: str, strategy: ChunkStrategy) -> IngestStats`:
    1. `text = load_file(path)`; если `""` → `IngestStats(chunks_produced=0, error="empty or unreadable")`
       (loader уже залогировал причину; пустой и повреждённый файл на этом уровне неразличимы — оба пропускаются).
    2. `redacted, pii = redactor.redact(text)`.
    3. `h = deduplicator.exact_hash(redacted)`; если `h in seen_hashes` →
       `IngestStats(duplicate_skipped=True)`; иначе добавить `h`.
    4. `chunks = chunker.chunk(redacted, strategy)`.
    5. для каждого чанка: `build_metadata(...)`; `sink.consume(chunk, meta)`.
    6. вернуть `IngestStats`.

### 5.4 `scripts/ingest_sample_docs.py`
- argparse: `--department` (default `general`), `--strategy` (`fixed`/`recursive`/`semantic`,
  default `recursive`), `--docs-dir` (default `docs/samples`).
- Обходит файлы каталога, tqdm-прогресс, общий `seen_hashes`, подключён к `PreprocessingSink`.
- В конце — сводка: всего файлов, чанков, PII найдено, дубликатов пропущено, ошибок.

## 6. Обработка ошибок
- Повреждённый файл / неизвестное расширение не валят весь прогон: скрипт ловит per-file,
  логирует, продолжает (фиксируется в `IngestStats.error`).
- Пустой каталог → скрипт печатает понятное сообщение и выходит без ошибки.
- Ошибки внутри loader логируются через structlog, наружу — пустая строка (не исключение).

## 7. Тестирование (TDD: RED → GREEN → REFACTOR)
- `test_loader.py`: txt happy-path; docx (фикстуру **генерим через python-docx** в setup);
  pdf (минимальный PDF генерим через **fpdf2**, dev-зависимость); диспетчер `load_file`;
  неизвестное расширение → `ValueError`; повреждённый файл → `""` + факт лога.
- `test_sink.py`: `consume` накапливает чанки; собранное доступно и в правильном порядке.
- `test_orchestrator.py`: полный путь с реальными preprocessing-компонентами; дедуп-скип
  при повторе; пустой/битый файл → 0 чанков; `pii_found` пробрасывается; число чанков совпадает.

## 8. Вне объёма (Фаза 3+) и «путь развития»
- **watcher.py** (Фаза 3): `DocumentWatcher(watchdog.FileSystemEventHandler)` следит за `docs/`,
  при новом `.pdf`/`.docx` кладёт путь в `asyncio.Queue`, воркер вызывает тот же
  `DocumentProcessor`, но с `QdrantIndexSink`. (Прод-аналог на AWS: S3 Events → SQS → Lambda.)
- Embeddings, Qdrant, `config.py` (pydantic Settings) — последующие фазы.

## 9. Позиционирование в Docker
Фаза 2 — чистый Python, **Docker не требует** (CLI на хосте, `impl/.venv`). Модель запуска
всей системы (фиксируем заранее, чтобы не терять контекст):
- **Dev-режим (гибрид):** инфраструктура (Qdrant/MLflow/Langfuse) в контейнерах, код проекта —
  на хосте в `.venv`. Быстрый цикл TDD. Так идём по фазам.
- **Demo-режим:** полный `docker compose up` — всё в контейнерах, включая api+ui из multi-stage
  Dockerfile. Это демо на защите и закрытие Занятия 13. ingest позже: `docker compose run --rm api python scripts/ingest_sample_docs.py`.
- **Ollama (Фаза 5, Windows + RTX 3090):** предпочтительно нативно (Windows-приложение, GPU из
  коробки), контейнеры обращаются по `host.docker.internal:11434`; контейнеризация Ollama с GPU
  (NVIDIA Container Toolkit / WSL2) — опция, решается на Фазе 5.

## 10. Зависимости
- Рантайм (новое): `pdfplumber`, `python-docx`, `tqdm`.
- Dev (новое): `fpdf2` (генерация PDF-фикстуры).
- Зафиксировать в `requirements.txt`. `watchdog` — отложен до Фазы 3.
