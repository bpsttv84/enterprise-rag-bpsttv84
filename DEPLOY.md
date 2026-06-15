# Розгортання та запуск — Enterprise RAG

> Як підняти проєкт з нуля, куди вписати власні ключі та які є варіанти розгортання.
> Архітектура — `docs/architecture.md`. Презентація — `../presentation.html` / `../presentation.pptx`.

## Що це

Мультитенантний RAG-асистент: документи → препроцесинг (PII, дедуп, chunking) → embeddings
(Gemini) → Qdrant → гібридний пошук (dense+BM25+RRF+BGE rerank) → генерація (локальна Ollama) →
оцінка (deterministic + LLM-judge + golden set + MLflow). Є agentic-режим (ReAct), LLMOps (Langfuse).

## Передумови

| Залежність | Навіщо | Де взяти |
|------------|--------|----------|
| Python 3.13 | запуск коду | python.org / winget |
| Docker + Compose | Qdrant, MLflow | docker.com |
| Ollama | локальна LLM | ollama.com → `ollama pull llama3.1:8b` |
| Gemini API key | embeddings | https://aistudio.google.com/apikey (free tier достатньо) |
| GPU (бажано) | швидкість LLM | тестовано на RTX 3090 24 ГБ; працює і на CPU (повільніше) |

## Крок за кроком

```powershell
# 1. Віртуальне середовище + залежності
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Ключі та конфіг: скопіювати шаблон і вписати СВОЇ значення
copy .env.example .env
```
Відкрити `.env` і вписати **свій** ключ:
```
GEMINI_API_KEY=ВАШ_КЛЮЧ            # обов'язково (embeddings)
FORCE_LOCAL_LLM=true               # генерація локально (Ollama), без платного Gemini
OLLAMA_MODEL=llama3.1:8b           # або інша локальна модель
# (опційно) LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY — якщо потрібне трасування
```
```powershell
# 3. Інфраструктура
docker compose up -d qdrant mlflow
ollama pull llama3.1:8b

# 4. Заповнити корпус демо-документами (hr/legal/eng/finance)
.\.venv\Scripts\python.exe scripts\seed_corpus.py

# 5а. Запит з командного рядка (без UI)
.\.venv\Scripts\python.exe scripts\query.py "Скільки днів щорічної відпустки?" --department hr
.\.venv\Scripts\python.exe scripts\query.py "Порівняй відпустки HR та інженерів" --agent --department general

# 5б. Веб-інтерфейс (API + UI)
.\.venv\Scripts\python.exe -m uvicorn src.api.main:app --port 8000
.\.venv\Scripts\python.exe -m streamlit run ui\app.py --server.port 8501
#   → UI: http://localhost:8501   MLflow: http://localhost:5000
```

## Перевірка

```powershell
.\.venv\Scripts\python.exe -m pytest -q          # 112 passed (зовнішні сервіси не потрібні)
.\.venv\Scripts\python.exe scripts\run_golden_eval.py   # метрики якості → MLflow
```
Очікувані агрегати golden-набору (12 питань): `fact_coverage≈1.00  retrieval_recall≈1.00
judge≈6-7/10  det_pass≈0.9  latency≈1.5-3с`.

## Варіанти розгортання

| Варіант | Коли | Як |
|---------|------|-----|
| **Локально (рекомендовано)** | демо, приватність, є GPU | `docker compose up -d` + Ollama локально; код на хості або в контейнерах |
| **GPU-сервер / on-prem** | продакшн, дані не покидають периметр | той самий `docker compose` на сервері з GPU (NVIDIA Container Toolkit) |
| **Повністю в контейнерах** | відтворюваність | `docker compose up -d` (Qdrant, MLflow, Ollama, API, UI з multi-stage Dockerfile) |

> ⚠️ **Streamlit Community Cloud (кнопка «Deploy») не підходить** для цього проєкту:
> воно не має GPU і не запускає Docker/Ollama, а система спирається на локальну LLM на GPU,
> Qdrant і MLflow. Сенс рішення — дані й модель **не покидають периметр**. Для хмари знадобився б
> GPU-сервер (напр. керована VM) із тим самим `docker compose`, а не безсерверний Streamlit Cloud.

## Опційно

- **LLMOps (Langfuse):** `docker compose --profile obs up -d langfuse langfuse-db`, вписати `LANGFUSE_*` у `.env`.
- **Масштабне демо (HotpotQA):** `pip install datasets` → `python scripts\ingest_benchmark.py --limit 150`.
- **Гібрид Ollama/Gemini:** `FORCE_LOCAL_LLM=false` (потрібен платний план Gemini для генерації).
- **GPU-прискорення reranker:** встановити CUDA-збірку torch (зараз CPU).

## Структура (ключове)

```
config.py                 # pydantic Settings (усі параметри + .env)
src/ingestion/            # loader, sink, orchestrator           (Заняття 2)
src/preprocessing/        # pii, dedup, chunker, metadata         (Заняття 3)
src/embeddings/ src/vectordb/   # Gemini embeddings + Qdrant      (Заняття 7, 8)
src/search/               # BM25, RRF, BGE reranker, retriever    (Заняття 7)
src/llm/ src/agents/      # Ollama/Gemini + router; QueryAgent    (Заняття 6, 11)
src/evaluation/ src/observability/   # judge, golden, MLflow; Langfuse  (Заняття 4/9/12)
src/api/ ui/              # FastAPI + Streamlit                   (Заняття 10)
Dockerfile docker-compose.yml        # multi-stage + оркестрація  (Заняття 13)
docs/ data/golden_set.json tests/    # документація, еталони, 112 тестів
```
