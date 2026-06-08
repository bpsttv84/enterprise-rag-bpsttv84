# impl/ — рабочая папка реализации учебного RAG

> Здесь живёт **код** дипломного RAG. Документация и спецификация — на уровень выше
> (`../agent_instruction.md`, `../.cursorrules.md`, `../analysis/`).
> Реализацию ведём через методологию **superpowers** (см. `../superpowers_setup.md`).

## Спецификация (что строим)
Источник истины по архитектуре и фазам — `../agent_instruction.md`:
ingestion → preprocessing (PII/dedup/chunking) → embeddings (Gemini) → Qdrant (hybrid+RRF+reranker)
→ LLM router (Ollama/Gemini) → evaluation (LLM-judge + MLflow) → FastAPI + Streamlit + Docker.

## Как ведём разработку (superpowers, по фазам)
Для каждой фазы из `agent_instruction.md` прогоняем цикл:
1. `brainstorming` — уточнить объём фазы;
2. `writing-plans` — план модуля;
3. `test-driven-development` — сначала тесты, затем реализация (RED → GREEN → REFACTOR);
4. `requesting-code-review` — ревью;
5. `finishing-a-development-branch` — закрыть фазу.

Порядок фаз (рекомендуемый старт — с preprocessing, как наиболее автономной):
preprocessing → ingestion → vectordb/embeddings → search → llm → evaluation → api/ui.

## Перед стартом
- Установить плагин superpowers (см. `../superpowers_setup.md`, раздел «Установка»).
- Инициализировать git в этой папке (нужно для worktrees/TDD-скиллов): `git init`.
- Создать `.env` с ключами (GEMINI_API_KEY и т.д.) — НЕ коммитить.

## Статус
- [x] superpowers установлен и проверен
- [x] git инициализирован
- [x] Фаза: preprocessing — ✅ 26 тестов зелёные (pii_redactor, deduplicator, chunker, metadata)
- [ ] Фаза: ingestion
- [ ] Фаза: vectordb + embeddings
- [ ] Фаза: search (hybrid + RRF + reranker)
- [ ] Фаза: llm router
- [ ] Фаза: evaluation (judge + MLflow)
- [ ] Фаза: api + ui + docker
