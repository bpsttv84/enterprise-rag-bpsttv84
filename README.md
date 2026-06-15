# Enterprise RAG (навчальний) — реалізація

Дипломний RAG: приймання документів → препроцесинг → векторизація → гібридний пошук →
генерація відповіді → оцінка якості → API/UI. Розроблено за методологією **superpowers**
(spec → plan → TDD), специфікація — у `../agent_instruction.md`.

## Архітектура (потік запиту)

```
Документи → loader (PDF/DOCX/TXT) → PII-редакція → дедуплікація → chunking
          → embeddings (Gemini te-004, 768d) → Qdrant (HNSW, payload-фільтри)

Запит → embedding → dense (Qdrant) + sparse (BM25) → RRF → BGE reranker (top-5)
      → context (lost-in-middle) → LLM router (Ollama локально / Gemini API)
      → deterministic eval + LLM-as-a-Judge + MLflow
```

## Структура

| Шлях | Призначення |
|------|-------------|
| `config.py` | pydantic Settings (всі параметри) |
| `src/ingestion/` | loader, sink (ChunkSink), orchestrator (DocumentProcessor) |
| `src/preprocessing/` | pii_redactor, deduplicator, chunker, metadata |
| `src/embeddings/` | Embedder (Gemini backend, lazy) |
| `src/vectordb/` | QdrantWrapper, QdrantIndexSink |
| `src/search/` | sparse (BM25), fusion (RRF), reranker (BGE), retriever (hybrid) |
| `src/llm/` | ollama_client, gemini_client, router, prompt_builder, types |
| `src/evaluation/` | deterministic, llm_judge, mlflow_tracker |
| `src/query_service.py` | online-потік: retrieve → context → router → eval |
| `src/factory.py` | збірка реальних сервісів із налаштувань |
| `src/api/` | FastAPI (health, /api/v1/query, /api/v1/ingest) |
| `ui/app.py` | Streamlit demo |
| `scripts/` | ingest_sample_docs, run_evaluation |

## Тести

```bash
.\.venv\Scripts\python.exe -m pytest -q     # всі тести (~74)
```
Зовнішні сервіси не потрібні: Qdrant тестується в `:memory:`, Gemini/Ollama/reranker —
через інʼєктовані фейки/мок-транспорт. Важкі залежності (torch, sentence-transformers,
mlflow, google-genai) імпортуються **ліниво**.

## Запуск (домашній ПК, RTX 3090 24GB)

1. Створити venv та поставити залежності:
   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
2. Скопіювати `.env.example` → `.env`, вписати `GEMINI_API_KEY`.
3. Підняти інфраструктуру:
   ```bash
   docker compose up -d        # qdrant + mlflow + ollama + api + ui
   docker exec -it <ollama> ollama pull llama3.1:8b
   ```
   Для GPU — розкоментувати блок `deploy` у `docker-compose.yml` (Ollama на RTX 3090).
4. Проіндексувати документи:
   ```bash
   python scripts/ingest_sample_docs.py docs/samples --department hr --strategy recursive
   ```
5. Відкрити UI: http://localhost:8501 · API: http://localhost:8000/docs · MLflow: http://localhost:5000
6. Прогнати оцінку: `python scripts/run_evaluation.py`

> **RTX 3090 24GB:** локальна LLM за замовчуванням `llama3.1:8b` (комфортно). Можна крупніше
> (напр. `qwen2.5:14b`) — змінити `OLLAMA_MODEL` у `.env`. BGE reranker використає GPU за
> наявності CUDA-збірки torch.

## Статус фаз

- [x] preprocessing (pii_redactor, deduplicator, chunker, metadata)
- [x] ingestion (loader, sink, orchestrator)
- [x] config (pydantic Settings)
- [x] embeddings + vectordb (Embedder, QdrantWrapper, QdrantIndexSink)
- [x] search (BM25, RRF, BGE reranker, HybridRetriever)
- [x] llm (Ollama, Gemini, router, prompt_builder)
- [x] evaluation (deterministic, LLM-judge, MLflow)
- [x] query_service + factory
- [x] api (FastAPI) + ui (Streamlit) + docker (multi-stage, compose)
