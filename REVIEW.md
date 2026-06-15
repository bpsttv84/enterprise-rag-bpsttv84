# Інструкція для перевіряючих — Enterprise RAG

> Як розгорнути й перевірити проєкт. Розраховано на чисту машину.
> Архітектура — `docs/architecture.md`. Презентація — `../presentation.html` / `../presentation.pptx`.

## Що це

Мультитенантний RAG-асистент: документи → препроцесинг (PII, дедуп, chunking) → embeddings
(Gemini) → Qdrant → гібридний пошук (dense+BM25+RRF+BGE rerank) → генерація (локальна Ollama) →
оцінка (deterministic + LLM-judge + golden set + MLflow). Є agentic-режим (ReAct), LLMOps (Langfuse).

## Передумови

| Залежність | Навіщо | Примітка |
|------------|--------|----------|
| Python 3.13 | запуск | `py -3.13` або system python |
| Docker + Compose | Qdrant, MLflow | `docker compose` |
| Ollama | локальна LLM | https://ollama.com — `ollama pull llama3.1:8b` |
| Gemini API key | embeddings | https://aistudio.google.com/apikey (free tier достатньо для embeddings) |
| GPU (бажано) | швидкість LLM | тестовано на RTX 3090 24 ГБ; працює і на CPU (повільніше) |

## Швидкий старт

```powershell
# 1. Віртуальне середовище + залежності
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Конфігурація: скопіювати шаблон і вписати ключ Gemini
copy .env.example .env
#   → відкрити .env, вписати GEMINI_API_KEY=...
#   (FORCE_LOCAL_LLM=true за замовч. → генерація повністю локальна, без платного Gemini)

# 3. Інфраструктура
docker compose up -d qdrant mlflow
ollama pull llama3.1:8b

# 4. Заповнити корпус демо-документами (hr/legal/eng/finance)
.\.venv\Scripts\python.exe scripts\seed_corpus.py

# 5а. Запит з CLI (без UI)
.\.venv\Scripts\python.exe scripts\query.py "Скільки днів щорічної відпустки?" --department hr
.\.venv\Scripts\python.exe scripts\query.py "Порівняй відпустки HR та інженерів" --agent --department general

# 5б. Або веб-інтерфейс (API + UI)
.\.venv\Scripts\python.exe -m uvicorn src.api.main:app --port 8000
.\.venv\Scripts\python.exe -m streamlit run ui\app.py --server.port 8501
#   → UI: http://localhost:8501   MLflow: http://localhost:5000
```

## Перевірка (що очікувати)

**Тести** (зовнішні сервіси НЕ потрібні — Qdrant `:memory:`, LLM/embeddings — фейки):
```powershell
.\.venv\Scripts\python.exe -m pytest -q      # очікувано: 112 passed
```

**Golden-set оцінка** (потрібен заповнений корпус + Ollama + Gemini key):
```powershell
.\.venv\Scripts\python.exe scripts\run_golden_eval.py
```
Очікувані агрегати (12 питань): `fact_coverage≈1.00  retrieval_recall≈1.00  judge≈6-7/10
det_pass≈0.9  latency≈1.5-3с`. Прогони з'являться у MLflow (`http://localhost:5000`).

**Завантаження власних документів:** у UI (сайдбар «Завантаження документів») або
`scripts\ingest_sample_docs.py <тека> --department <відділ>`. Підтримка PDF/DOCX/TXT;
PII знеособлюється, дублікати відсіюються.

## Опційно

- **LLMOps (Langfuse):** `docker compose --profile obs up -d langfuse langfuse-db`, вписати
  `LANGFUSE_*` у `.env`. Без ключів трасування вимкнено (no-op).
- **Масштабне демо (HotpotQA):** `pip install datasets` →
  `python scripts\ingest_benchmark.py --limit 150` (namespace `benchmark`).
- **Гібрид Ollama/Gemini для генерації:** `FORCE_LOCAL_LLM=false` (потрібен платний план Gemini).

## Структура (ключове)

```
config.py                 # pydantic Settings
src/ingestion/            # loader, sink (ChunkSink), orchestrator (Заняття 2)
src/preprocessing/        # pii, dedup, chunker, metadata (Заняття 3)
src/embeddings/           # Embedder (Gemini) (Заняття 7)
src/vectordb/             # QdrantWrapper, QdrantIndexSink (Заняття 8)
src/search/               # sparse(BM25), fusion(RRF), reranker(BGE), retriever (Заняття 7)
src/llm/                  # ollama, gemini, router, prompt_builder (Заняття 6)
src/agents/               # QueryAgent ReAct (Заняття 11)
src/evaluation/           # deterministic, llm_judge, golden, mlflow (Заняття 4/9)
src/observability/        # langfuse_tracer (Заняття 12)
src/api/ · ui/            # FastAPI + Streamlit (Заняття 10)
Dockerfile · docker-compose.yml   # multi-stage + оркестрація (Заняття 13)
docs/                     # architecture.md, appendix_ml_background.md, superpowers/{specs,plans}
data/golden_set.json      # еталонний набір для оцінки
tests/                    # 112 тестів
```
