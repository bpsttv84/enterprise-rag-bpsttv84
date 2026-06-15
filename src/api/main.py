"""FastAPI app. # Lesson 10 — async API, versioned routes, health, DI for testability"""
from fastapi import Depends, FastAPI

from src.api.deps import get_ingest_processor, get_query_service
from src.api.models import (
    HealthResponse,
    IngestRequest,
    IngestResponse,
    QueryRequest,
    QueryResponse,
)


def create_app(query_service=None, ingest_processor=None, autostart: bool = False) -> FastAPI:
    app = FastAPI(title="Enterprise RAG (study)", version="1.0.0")
    if query_service is not None:
        app.state.query_service = query_service
    if ingest_processor is not None:
        app.state.ingest_processor = ingest_processor

    if autostart:
        @app.on_event("startup")
        async def _startup() -> None:  # noqa: D401 — собрать реальные сервисы из env
            import structlog

            from config import get_settings
            from src.factory import build_ingest_processor, build_query_service

            log = structlog.get_logger()
            settings = get_settings()
            for attr, builder in (
                ("query_service", build_query_service),
                ("ingest_processor", build_ingest_processor),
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

    return app


app = create_app(autostart=True)
