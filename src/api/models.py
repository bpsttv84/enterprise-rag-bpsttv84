"""API request/response schemas (pydantic). # Lesson 10 — typed API contracts"""
from pydantic import BaseModel


class QueryRequest(BaseModel):
    query: str
    department: str = "general"


class SourceItem(BaseModel):
    chunk_id: str
    text: str
    score: float
    source_file: str = ""
    department: str = ""


class QueryResponse(BaseModel):
    answer: str
    sources: list[SourceItem]
    model_used: str
    complexity: str
    latency_ms: float
    deterministic_passed: bool | None = None
    retrieved: int = 0
    deterministic: dict = {}


class AgentQueryResponse(BaseModel):
    answer: str
    is_complex: bool
    sub_queries: list[str] = []
    reflection_score: float = 0.0
    model_used: str = ""
    sources: list[SourceItem] = []


class IngestRequest(BaseModel):
    file_path: str
    department: str = "general"
    strategy: str = "recursive"


class IngestResponse(BaseModel):
    source_file: str
    chunks_produced: int = 0
    pii_found: int = 0
    duplicate_skipped: bool = False
    error: str | None = None


class HealthResponse(BaseModel):
    status: str


class StatsResponse(BaseModel):
    collection: str
    points: int
    embedding_model: str
    embedding_dim: int
    llm_model: str
