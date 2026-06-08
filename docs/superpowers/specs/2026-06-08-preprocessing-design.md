# Дизайн фазы Preprocessing — учебный RAG

> Спецификация фазы preprocessing дипломного RAG. Источник истины по требованиям —
> `../../../../agent_instruction.md` (ФАЗА 1) и `../../../../.cursorrules.md`.
> Дата: 2026-06-08.

## 1. Цель и контекст

Фаза preprocessing — это набор автономных юнитов очистки и подготовки текста перед
векторизацией: знеособлення PII, дедупликация, разбиение на чанки, обогащение метаданными.
Реализуется в рамках дипломной работы; код — в `impl/src/preprocessing/`.

**Объём этой фазы (согласовано):**
- 4 модуля-юнита + unit-тесты к каждому.
- Сборка в единый pipeline — НЕ здесь (будет в фазе индексации).
- Подход: гибрид с интерфейсами — базовая реализация по курсу + швы (Protocols / callable)
  для опционального подключения продакшн-апгрейдов (Presidio, MinHash/LSH, token-aware).

## 2. Соответствие исходной архитектуре (ФАЗА 1)

| Требование | Реализация | Статус |
|---|---|---|
| `PIIRedactor.redact(text)->tuple[str,int]`, 8 regex-паттернов, плейсхолдеры | да | ✅ |
| `Deduplicator`: `exact_hash`, `is_duplicate`, `fuzzy_similarity`, `FUZZY_THRESHOLD=0.85` | да | ✅ |
| `DocumentChunker`: enum 3 стратегии, `chunk(text,strategy)`, `RecursiveCharacterTextSplitter`, semantic-merge | да | ✅ |
| `ChunkMetadata` dataclass + `build_metadata()` | да | ✅ |
| Тесты: PII ≥8, dedup, chunker (3 стратегии + overlap) | да (+ metadata) | ✅ |
| Стандарты `.cursorrules`: type hints, docstrings, dataclasses, structlog, комментарии `# Lesson 3`, тесты зеркалят src, LangChain только для splitters | да | ✅ |
| `CHUNK_SIZE=512`, `CHUNK_OVERLAP=64` | дефолты конструктора = 512/64 | ✅ |

**Аддитивные швы** (не меняют требуемые публичные интерфейсы): `PIIDetector`,
`SimilarityStrategy` (Protocol), `length_function` (callable). Соответствуют принципу
изоляции из `.cursorrules` и закрывают пункты gap-анализа как «путь развития».

## 3. Структура

```
impl/
├── src/preprocessing/
│   ├── __init__.py
│   ├── pii_redactor.py
│   ├── deduplicator.py
│   ├── chunker.py
│   └── metadata.py
├── tests/preprocessing/
│   ├── __init__.py
│   ├── test_pii_redactor.py
│   ├── test_deduplicator.py
│   ├── test_chunker.py
│   └── test_metadata.py
├── requirements.txt
├── pyproject.toml            # конфигурация pytest
└── .gitignore
```

## 4. Модули (контракты)

### 4.1 `pii_redactor.py`
- `class PIIRedactor` с конструктором `__init__(detector: PIIDetector | None = None)` (дефолт — `RegexPIIDetector`).
- `redact(text: str) -> tuple[str, int]` → `(обезличенный_текст, количество_замен)`.
- **Шов:** `PIIDetector(Protocol)` с методом `detect(text) -> list[Match]`; дефолтный
  `RegexPIIDetector` инкапсулирует 8 паттернов. Будущий `PresidioPIIDetector` подключается без правок `PIIRedactor`.
- 8 паттернов и плейсхолдеры:
  | # | Тип | Плейсхолдер |
  |---|-----|-------------|
  | 1 | email | `[EMAIL]` |
  | 2 | phone (UA +380 и межд.) | `[PHONE]` |
  | 3 | SSN | `[SSN]` |
  | 4 | credit card | `[CARD]` |
  | 5 | РНОКПП (10 цифр) | `[TAX_ID]` |
  | 6 | passport UA (2 літери + 6 цифр) | `[PASSPORT]` |
  | 7 | IP address | `[IP]` |
  | 8 | IBAN UA | `[IBAN]` |
- Порядок применения паттернов фиксирован (длинные/структурные — IBAN, card — раньше коротких числовых), чтобы избежать частичных совпадений.
- Комментарий в коде: `# Lesson 3 — PII Redaction pattern`.

### 4.2 `deduplicator.py`
- `class Deduplicator` с конструктором `__init__(strategy: SimilarityStrategy | None = None)` (дефолт — `SequenceMatcherStrategy`).
- `exact_hash(text: str) -> str` — SHA-256 нормализованного текста (нормализация: lower + схлопывание пробелов).
- `is_duplicate(text: str, seen_hashes: set[str]) -> bool` — по точному хешу.
- `fuzzy_similarity(a: str, b: str) -> float` — через выбранную стратегию (дефолт `difflib.SequenceMatcher`).
- `FUZZY_THRESHOLD: float = 0.85`.
- **Шов:** `SimilarityStrategy(Protocol)` с `similarity(a,b)->float`; позже — MinHash/LSH для масштаба.
- Комментарий: `# Lesson 3 — Deduplication: exact + fuzzy`.

### 4.3 `chunker.py`
- `class ChunkStrategy(Enum)`: `FIXED`, `RECURSIVE`, `SEMANTIC`.
- `class DocumentChunker`, конструктор `__init__(chunk_size: int = 512, overlap: int = 64, length_function: Callable[[str], int] = len)`.
- `chunk(text: str, strategy: ChunkStrategy) -> list[str]`.
  - **FIXED** — скользящее окно размером `chunk_size` с перекрытием `overlap`, измерение через `length_function`.
  - **RECURSIVE** — `langchain_text_splitters.RecursiveCharacterTextSplitter` (с тем же `chunk_size`/`overlap`/`length_function`).
  - **SEMANTIC** — разбивка по абзацам (двойной перенос `\n\n`), затем слияние мелких абзацев до `chunk_size`. Абзац длиннее `chunk_size` остаётся отдельным чанком и НЕ дробится (соответствует курсовой спецификации; дробление крупных абзацев — возможный будущий апгрейд).
- **Шов:** `length_function` (символы по умолчанию → token-aware tiktoken позже).
- Комментарий: `# Lesson 3 — Chunking strategies`.

### 4.4 `metadata.py`
- `@dataclass class ChunkMetadata`:
  `source_id: str` (SHA-256 исходного файла), `source_file: str`, `department: str`,
  `chunk_index: int`, `total_chunks: int`, `strategy: str`, `char_count: int`,
  `pii_found: int`, `created_at: str` (ISO 8601).
- `build_metadata(file_path: str, department: str, chunk_idx: int, total: int, strategy: str, pii_count: int) -> ChunkMetadata`.

## 5. Обработка ошибок
- `redact("")` → `("", 0)`; `chunk("", ...)` → `[]`.
- Неизвестная стратегия в `chunk` → `ValueError`.
- `fuzzy_similarity("", "")` → `1.0` (две пустые строки считаем идентичными); `fuzzy_similarity(x, "")` при непустом `x` → `0.0`.
- Ошибки не «глотаем»; логирование через `structlog`.

## 6. Тестирование (TDD: RED → GREEN → REFACTOR)
- `test_pii_redactor.py`: ≥8 тестов (по одному на паттерн) + корректный счётчик замен + чистый текст без ложных замен.
- `test_deduplicator.py`: точный дубль, почти-дубль выше порога, почти-дубль ниже порога, разные тексты, нормализация (регистр/пробелы).
- `test_chunker.py`: все 3 стратегии, корректность overlap у FIXED, пустой вход, неизвестная стратегия → `ValueError`, кастомный `length_function` действительно используется.
- `test_metadata.py`: `build_metadata` заполняет все поля корректно, `created_at` в ISO.

## 7. Зависимости
- Рантайм: `langchain-text-splitters` (для RECURSIVE), `structlog`.
- Dev: `pytest`.
- НЕ реализуем сейчас (только швы): `presidio-analyzer`, MinHash/LSH (`datasketch`), `tiktoken`.

## 8. Вне объёма
Загрузка документов (ingestion), эмбеддинги, Qdrant, оркестрация pipeline, config.py (pydantic Settings) — последующие фазы.

## 9. Подготовка окружения (перед TDD)
Корневой `F:\_r_d\.venv` сломан (python.exe указывает на несуществующий путь). Перед реализацией:
- создать `impl/.venv` рабочим интерпретатором Python 3.11+;
- установить `pytest`, `langchain-text-splitters`, `structlog`;
- зафиксировать в `requirements.txt`.
