"""FastAPI app. # Lesson 10 — async API, versioned routes, health, DI for testability"""
from fastapi import Depends, FastAPI, File, Form, UploadFile

from src.api.deps import get_ingest_processor, get_query_agent, get_query_service
from src.api.models import (
    AgentQueryResponse,
    HealthResponse,
    IngestRequest,
    IngestResponse,
    QueryRequest,
    QueryResponse,
    StatsResponse,
)


def create_app(
    query_service=None, ingest_processor=None, query_agent=None, autostart: bool = False
) -> FastAPI:
    app = FastAPI(title="Enterprise RAG (study)", version="1.0.0")
    if query_service is not None:
        app.state.query_service = query_service
    if ingest_processor is not None:
        app.state.ingest_processor = ingest_processor
    if query_agent is not None:
        app.state.query_agent = query_agent

    if autostart:
        @app.on_event("startup")
        async def _startup() -> None:  # noqa: D401 — собрать реальные сервисы из env
            import structlog

            from config import get_settings
            from src.factory import (
                build_ingest_processor,
                build_query_agent,
                build_query_service,
            )

            log = structlog.get_logger()
            settings = get_settings()
            for attr, builder in (
                ("query_service", build_query_service),
                ("ingest_processor", build_ingest_processor),
                ("query_agent", build_query_agent),
            ):
                try:
                    setattr(app.state, attr, builder(settings))
                except Exception as exc:  # noqa: BLE001 — сервис может быть недоступен
                    log.warning("autostart_failed", component=attr, error=str(exc))

    @app.get("/health", response_model=HealthResponse)
    async def health() -> HealthResponse:
        return HealthResponse(status="ok")

    @app.post("/api/v1/query", response_model=QueryResponse)
    async def query(req: QueryRequest, svc=Depends(get_query_service)) -> QueryResponse:
        ans = await svc.answer(req.query, req.department)
        return QueryResponse(
            answer=ans.answer,
            sources=ans.sources,
            model_used=ans.model_used,
            complexity=ans.complexity,
            latency_ms=ans.latency_ms,
            deterministic_passed=ans.deterministic_passed,
            retrieved=ans.retrieved,
            deterministic=ans.deterministic,
        )

    @app.post("/api/v1/agent", response_model=AgentQueryResponse)
    async def agent_query(req: QueryRequest, agent=Depends(get_query_agent)) -> AgentQueryResponse:
        """Agentic RAG (Lesson 11): decomposition + multi-hop retrieval + self-reflection."""
        ans = await agent.run(req.query, req.department)
        return AgentQueryResponse(
            answer=ans.answer,
            is_complex=ans.is_complex,
            sub_queries=ans.sub_queries,
            reflection_score=ans.reflection_score,
            model_used=ans.model_used,
            sources=ans.sources,
        )

    @app.post("/api/v1/ingest", response_model=IngestResponse)
    async def ingest(req: IngestRequest, proc=Depends(get_ingest_processor)) -> IngestResponse:
        from src.preprocessing.chunker import ChunkStrategy

        stats = proc.process_file(req.file_path, req.department, ChunkStrategy(req.strategy))
        return IngestResponse(
            source_file=stats.source_file,
            chunks_produced=stats.chunks_produced,
            pii_found=stats.pii_found,
            duplicate_skipped=stats.duplicate_skipped,
            error=stats.error,
        )

    @app.post("/api/v1/ingest/file", response_model=IngestResponse)
    async def ingest_file(
        file: UploadFile = File(...),
        department: str = Form("general"),
        strategy: str = Form("recursive"),
        proc=Depends(get_ingest_processor),
    ) -> IngestResponse:
        """Завантаження файла через multipart: зберегти в temp → проіндексувати."""
        import os
        import tempfile
        from pathlib import Path

        from src.preprocessing.chunker import ChunkStrategy

        suffix = Path(file.filename or "upload.txt").suffix or ".txt"
        data = await file.read()
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        try:
            tmp.write(data)
            tmp.close()
            stats = proc.process_file(tmp.name, department, ChunkStrategy(strategy))
        finally:
            os.unlink(tmp.name)
        return IngestResponse(
            source_file=file.filename or stats.source_file,
            chunks_produced=stats.chunks_produced,
            pii_found=stats.pii_found,
            duplicate_skipped=stats.duplicate_skipped,
            error=stats.error,
        )

    @app.get("/api/v1/stats", response_model=StatsResponse)
    async def stats() -> StatsResponse:
        """Стан системи: скільки точок у колекції + активні моделі."""
        from config import get_settings

        s = get_settings()
        points = -1
        try:
            from qdrant_client import QdrantClient

            c = QdrantClient(host=s.QDRANT_HOST, port=s.QDRANT_PORT)
            points = c.count(s.COLLECTION_NAME, exact=True).count
        except Exception:  # noqa: BLE001 — колекції може ще не бути
            points = -1
        return StatsResponse(
            collection=s.COLLECTION_NAME,
            points=points,
            embedding_model=s.EMBEDDING_MODEL,
            embedding_dim=s.EMBEDDING_DIM,
            llm_model=s.OLLAMA_MODEL,
        )

    return app


app = create_app(autostart=True)
