# Архітектура — Enterprise RAG (навчальний проєкт)

> Мультитенантна RAG-система: приймання документів → препроцесинг → векторизація →
> гібридний пошук → генерація відповіді локальною LLM → оцінка якості.
> Розроблено за методологією **spec → plan → TDD**. 112 автотестів.

## 1. Огляд потоку

### Індексація (offline)
```
Документ (.pdf/.docx/.txt)
  → loader            (pdfplumber / python-docx)            # Lesson 2
  → PII-редакція      (8 regex-патернів → [EMAIL]/[PHONE]…) # Lesson 3
  → дедуплікація      (SHA-256 + fuzzy, поріг 0.85)         # Lesson 3
  → chunking          (fixed / recursive / semantic)        # Lesson 3
  → embeddings        (Gemini gemini-embedding-001, 3072d)  # Lesson 7
  → Qdrant            (HNSW, payload-індекси, namespace)    # Lesson 8
```

### Запит (online)
```
Запит → embedding (Gemini)
      → dense (Qdrant, фільтр по department) + sparse (BM25, фільтр по department)  # Lesson 7
      → RRF fusion (k=60)                                                            # Lesson 7
      → BGE reranker (cross-encoder, top-50 → top-5)                                 # Lesson 7
      → build_context ("lost in the middle": найкращий чанк першим)                  # Lesson 7
      → LLM router (прості → Ollama; складні → Gemini/Ollama)                        # Lesson 6
      → deterministic checks + LLM-as-a-Judge + MLflow                               # Lesson 4/6/9
```

### Agentic RAG (multi-hop)
```
Складний запит → QueryAgent:
   classify → decompose (підпитання) → retrieval по кожному → synthesize → self-reflection  # Lesson 11
```

## 2. Sequence diagram (Mermaid)

```mermaid
sequenceDiagram
    actor User
    participant API as FastAPI
    participant QS as QueryService
    participant EMB as Embedder (Gemini)
    participant QD as Qdrant (dense)
    participant BM as BM25 (sparse)
    participant RR as BGE Reranker
    participant LLM as Ollama (GPU)
    participant EV as Evaluator + MLflow

    User->>API: POST /api/v1/query {query, department}
    API->>QS: answer(query, department)
    QS->>EMB: embed_text(query)
    EMB-->>QS: vector[3072]
    QS->>QD: search(vector, department, top_k=50)
    QS->>BM: search(query, department, top_k=50)
    QS->>QS: RRF fusion
    QS->>RR: rerank(query, candidates) -> top_5
    QS->>QS: build_context (lost-in-the-middle)
    QS->>LLM: generate(prompt, system)
    LLM-->>QS: answer
    QS->>EV: deterministic checks
    QS-->>API: {answer, sources, model, latency, deterministic}
    API-->>User: QueryResponse
```

## 3. Payload-схема точки в Qdrant

| Поле | Тип | Призначення |
|------|-----|-------------|
| `text` | string | Оригінальний (обезличений) текст чанка — для контексту |
| `source_id` | keyword (idx) | SHA-256 шляху файла |
| `source_file` | string | Ім'я документа (показується у джерелах) |
| `department` | keyword (idx) | Namespace / мультитенантність |
| `chunk_index` / `total_chunks` | int | Позиція чанка |
| `strategy` | string | Стратегія chunking |
| `char_count` / `pii_found` | int | Метадані препроцесингу |
| `created_at` | keyword (idx) | ISO 8601, для версіонування |

Vector: `size=3072, distance=COSINE`, HNSW `m=16, ef_construct=100`.

## 4. Компонент → заняття курсу

| Шар | Модуль | Заняття |
|-----|--------|---------|
| Ingestion | `src/ingestion/` (loader, sink, orchestrator) | 2 |
| Preprocessing | `src/preprocessing/` (pii, dedup, chunker, metadata) | 3 |
| Embeddings | `src/embeddings/embedder.py` | 7 |
| Vector DB | `src/vectordb/` (qdrant_client, index_sink) | 8 |
| Hybrid search | `src/search/` (sparse, fusion, reranker, retriever) | 7 |
| LLM + routing | `src/llm/` (ollama, gemini, router, prompt_builder) | 6 |
| Agentic RAG | `src/agents/query_agent.py` | 11 |
| Evaluation | `src/evaluation/` (deterministic, llm_judge, golden, mlflow) | 4, 6, 9 |
| API | `src/api/` (FastAPI, DI, versioned routes) | 10 |
| UI / Ops | `ui/app.py`, `Dockerfile`, `docker-compose.yml` | 13 |

## 5. Принципи дизайну

- **Інверсія залежностей / шви через `Protocol`**: `ChunkSink`, `EmbeddingBackend`,
  `PIIDetector`, `SimilarityStrategy`. Компоненти замінні без переписування пайплайну
  (напр. заглушку `PreprocessingSink` замінив `QdrantIndexSink`).
- **Ленива ініціалізація** важких залежностей (torch, sentence-transformers, google-genai,
  mlflow) — модулі імпортуються без них, тести підставляють фейки.
- **Тестованість**: усі сервіси інжектуються; 112 юніт-тестів без зовнішніх сервісів
  (Qdrant `:memory:`, фейкові LLM/embeddings).
- **Мультитенантність**: фільтр по `department` і в dense (Qdrant payload-filter), і в
  sparse (BM25) гілках.

## 6. Конфігурація запуску

- **FORCE_LOCAL_LLM=true** (за замовч.): генерація повністю локальна (Ollama) — працює без
  платного плану Gemini. `false` → гібрид (прості → Ollama, складні → Gemini API).
- Embeddings — завжди Gemini (`gemini-embedding-001`, 3072d).
- Deploy: `docker compose` (Qdrant + MLflow + Ollama + API + UI); код — multi-stage Dockerfile.

## 7. Production scaling path (Lesson 14)

| Компонент | Зараз (Compose) | Production (K8s) |
|-----------|------------------|------------------|
| Qdrant | 1 контейнер | StatefulSet + PVC |
| API | 1 контейнер | Deployment + HPA (по p95 latency) |
| Ollama | 1 контейнер/нативно | DaemonSet на GPU-нодах |
| BM25 sparse | in-memory | нативний sparse-індекс Qdrant (SPLADE/BM25) |

> Перехід Compose → K8s = Helm chart + HPA; sparse-пошук → нативний Qdrant sparse-vector.
