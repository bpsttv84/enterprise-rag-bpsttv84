"""FastAPI dependencies — достают сервисы из app.state (переопределяемо в тестах)."""
from fastapi import HTTPException, Request


def get_query_service(request: Request):
    svc = getattr(request.app.state, "query_service", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="query service not configured")
    return svc


def get_ingest_processor(request: Request):
    proc = getattr(request.app.state, "ingest_processor", None)
    if proc is None:
        raise HTTPException(status_code=503, detail="ingest processor not configured")
    return proc


def get_query_agent(request: Request):
    agent = getattr(request.app.state, "query_agent", None)
    if agent is None:
        raise HTTPException(status_code=503, detail="query agent not configured")
    return agent
