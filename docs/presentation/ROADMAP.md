# ROADMAP — Enterprise RAG (учебный трек, дипломная работа)

> Статус и план реализации проектной работы курса AI Engineering.
> Назначение: единая «карта» для любого агента/сессии — где мы, что дальше, что нужно для сдачи.
> Обновлять при завершении каждой фазы. Подробный лог сессий — в `../_session-history/`.

**Последнее обновление:** 2026-06-15 (пайплайн реализован полностью + Track B + handover-артефакты)

> 🎉 **СТАТУС: проект реализован ПОЛНОСТЬЮ и готов к передаче.** Весь pipeline (фазы 1-7) +
> Track B (агенты, Langfuse, golden-eval, namespace, документация) на ветке `feat/rag-pipeline`,
> **112 тестов зелёные**, запущено вживую (Qdrant+Ollama+MLflow), метрики получены.
> Для проверяющих — `impl/REVIEW.md`. Презентация — `presentation.html` + `presentation.pptx`.

---

## 1. Цель работы

Построить **Enterprise multi-tenant RAG**-систему как дипломную работу курса AI Engineering, которая:
- демонстрирует **применение тем курса** (14 занятий);
- имеет **работающее демо** (загрузка документов → вопрос → ответ с источниками);
- сопровождена **документацией** (архитектура, обоснование решений, привязка компонент→занятие);
- защищается устно (вопросы по технологиям → cheat sheet в `analysis/04_improvement_plan.md`).

Оценка = охват тем курса + качество кода/архитектуры + работающее демо + защита.

---

## 2. Текущий статус

| Область | Статус |
|---------|--------|
| Код (`impl/`) — все фазы 1-7 | ✅ preprocessing, ingestion, embeddings, vectordb, search, llm, evaluation, api, ui |
| Track B (баллы) | ✅ QueryAgent/ReAct (зан.11), Langfuse (зан.12), golden-eval/RAGAS-like (зан.9), namespace-фикс, multi-stage Docker (зан.13) |
| Тесты | ✅ **112 passed** (TDD) |
| Документация | ✅ `docs/architecture.md`, `docs/appendix_ml_background.md` (зан.5), `REVIEW.md` |
| Запуск вживую | ✅ Qdrant+Ollama(GPU)+MLflow; реальный e2e; метрики в MLflow |
| Демо/презентация | ✅ Streamlit UI + `presentation.html` + `presentation.pptx` (с заметками) |
| Окружение | ✅ Docker, Ollama (llama3.1:8b), Gemini key, **RTX 3090 24GB**, Python 3.13 |

### Выміряні метрики (golden set, n=12)
`fact_coverage 1.00 · retrieval_recall 1.00 · LLM-judge 6.42/10 · deterministic 0.92 · latency ≈3с`

### Ключевые отклонения от исходного дизайна (важно для защиты)
- **Embeddings:** `text-embedding-004` выведена Google из строя → **`gemini-embedding-001` (3072d)**.
- **Генерация:** Gemini `generate_content` free-tier квота=0 → **полностью локально на Ollama**
  (флаг `FORCE_LOCAL_LLM`; гибрид сохранён для случая с биллингом). Бонус: данные не покидают периметр.
- **Железо:** фактически **RTX 3090 24GB** (в старых доках был RTX 3050 — устарело).

---

## 3. Путь до сдачи — 3 трека

### 🦴 Трек A — «Хребет» (код, фазы 2–7)

| Фаза | Что | Статус |
|------|-----|--------|
| 1. Preprocessing | PII, dedup, chunking, metadata | ✅ Готово (26 тестов) |
| **2. Ingestion** | загрузка PDF/DOCX/TXT + batch-скрипт + шов `ChunkSink` | ⬅️ **в работе** |
| 3. Vector DB + Embeddings | Qdrant (768-dim, payload-индексы) + Gemini text-embedding-004 | ❌ |
| 4. Search | BM25 + RRF + BGE reranker + lost-in-middle prompt | ❌ |
| 5. LLM Router | Ollama (local) + Gemini API + роутинг по сложности | ❌ |
| 6. Evaluation | LLM-as-Judge + deterministic checks + MLflow | ❌ |
| 7. API + UI | FastAPI + Streamlit + Docker Compose | ❌ |

### ⭐ Трек B — «Баллы» (закрытие пробелов, поверх хребта)

| Задача | Занятие | Риск | Оценка |
|--------|---------|------|--------|
| QueryAgent / ReAct (decomposition + self-reflection) | 11 | 🔴 | 4–6 ч |
| Langfuse LLMOps observability | 12 | 🔴 | 3–5 ч |
| Multi-stage Dockerfile + .dockerignore + GPU | 13 | 🟡 | 2–3 ч |
| Appendix: теория трансформеров | 5 | 🔴 (теория) | 2–3 ч |
| API security (auth, rate-limit, /api/v1) | 10 | 🟡 | 2–3 ч |
| RAGAS evaluation | 9 | 🟢 | 2 ч |
| K8s production path (документация) | 14 | 🟠 | 1 ч |
| Business case | 1 | 🟡 | 1 ч |

### 📄 Трек C — «Документы + демо»

- `docs/architecture.md` (sequence diagram + payload schema + компонент→занятие)
- `docs/appendix_ml_background.md`, `docs/llmops.md`, `docs/container_strategy.md`, `docs/business_case.md`
- Демо-документы (с PII, дубликатами, разными отделами), прогон eval, скриншоты MLflow/Langfuse
- 5 демо-запросов (hybrid > vector, reranking, namespace isolation, LLM routing, judge ловит галлюцинацию)
- Репетиция защиты по cheat sheet

---

## 4. Чек-лист готовности к защите

- [ ] Работающий сквозной pipeline (минимум фазы 2–5 + минимальный UI/CLI)
- [ ] Демо: индексация → вопросы → ответы + источники + метрики
- [ ] Закрыты 🔴-пробелы: агенты + Langfuse + Docker
- [ ] `architecture.md` с диаграммой и привязкой компонент→занятие
- [ ] Ответы на cheat-sheet вопросы (черновик в `analysis/04_improvement_plan.md`)

---

## 5. Стратегия и порядок

- **Подход:** линейно по фазам `agent_instruction.md`, через методологию superpowers
  (brainstorming → writing-plans → executing-plans → TDD).
- **Порядок:** довести хребет (фазы 2→3→4→5, затем минимальный 7) до сквозного демо →
  затем баллы (агент, Langfuse, Docker) → затем документы и репетиция.
- Старый план улучшений (`04_improvement_plan.md`, «3 недели») предполагал **готовый хребет** —
  поэтому сначала хребет, потом улучшения.

---

## 6. Текущее решение по Фазе 2 (Ingestion)

**Объём: вариант ①** — loaders + шов `ChunkSink` + batch-скрипт; watcher отложен до Фазы 3
(где он будет лить сразу в Qdrant). Дизайн watcher описать в спеке, но код — позже.

Дизайн фазы — в `impl/docs/superpowers/specs/` (создаётся в текущей сессии brainstorming).
