"""Сборка реальных компонентов из настроек (runtime wiring). Не юнит-тестируется — нужны сервисы."""
from qdrant_client import QdrantClient

from config import Settings
from src.embeddings.embedder import Embedder, GeminiEmbeddingBackend
from src.evaluation.deterministic import DeterministicEvaluator
from src.agents.query_agent import QueryAgent
from src.ingestion.orchestrator import DocumentProcessor
from src.llm.gemini_client import GeminiClient
from src.llm.ollama_client import OllamaClient
from src.llm.router import LLMRouter
from src.observability.langfuse_tracer import LangfuseTracer
from src.preprocessing.chunker import DocumentChunker
from src.preprocessing.deduplicator import Deduplicator
from src.preprocessing.pii_redactor import PIIRedactor
from src.query_service import QueryService
from src.search.reranker import BGEReranker
from src.search.retriever import HybridRetriever
from src.search.sparse import BM25Index
from src.vectordb.index_sink import QdrantIndexSink
from src.vectordb.qdrant_client import QdrantWrapper


def _qdrant(settings: Settings) -> QdrantWrapper:
    client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
    wrapper = QdrantWrapper(settings.COLLECTION_NAME, settings.EMBEDDING_DIM, client)
    wrapper.ensure_collection()
    return wrapper


def _embedder(settings: Settings) -> Embedder:
    return Embedder(GeminiEmbeddingBackend(settings.GEMINI_API_KEY, settings.EMBEDDING_MODEL))


def build_query_service(settings: Settings) -> QueryService:
    qdrant = _qdrant(settings)
    bm25 = BM25Index()
    bm25.build(qdrant.scroll_all())  # корпус для sparse-поиска из Qdrant
    retriever = HybridRetriever(
        _embedder(settings),
        qdrant,
        bm25,
        BGEReranker(settings.RERANKER_MODEL),
        settings.TOP_K_DENSE,
        settings.TOP_K_SPARSE,
        settings.TOP_K_RERANK,
        settings.RRF_K,
    )
    # Гібридний роутер (Заняття 6): прості запити → локальна Ollama, складні → Gemini API.
    # FORCE_LOCAL_LLM=true → обидва маршрути на Ollama (запуск без платного плану Gemini).
    ollama = OllamaClient(settings.OLLAMA_HOST, settings.OLLAMA_MODEL)
    if settings.FORCE_LOCAL_LLM:
        complex_client = ollama
    else:
        complex_client = GeminiClient(
            settings.GEMINI_API_KEY, settings.GEMINI_LLM_MODEL, settings.GEMINI_PRO_MODEL
        )
    router = LLMRouter(ollama, complex_client, settings.SIMPLE_QUERY_MAX_LEN)
    tracer = LangfuseTracer(
        settings.LANGFUSE_PUBLIC_KEY, settings.LANGFUSE_SECRET_KEY, settings.LANGFUSE_HOST
    )  # no-op без ключів
    return QueryService(retriever, router, DeterministicEvaluator(), tracer=tracer)


def build_judge_generate(settings: Settings):
    """async callable (prompt, system)->LLMResponse для LLM-as-a-Judge.

    FORCE_LOCAL_LLM=true → суддя локально (Ollama). Інакше — Gemini Pro (потрібен біллінг).
    """
    if settings.FORCE_LOCAL_LLM:
        return OllamaClient(settings.OLLAMA_HOST, settings.OLLAMA_MODEL).generate
    return GeminiClient(
        settings.GEMINI_API_KEY, settings.GEMINI_LLM_MODEL, settings.GEMINI_PRO_MODEL
    ).generate_pro


def build_query_agent(settings: Settings) -> QueryAgent:
    """Agentic RAG (Lesson 11): обгортка над QueryService з decomposition + self-reflection."""
    svc = build_query_service(settings)
    llm = OllamaClient(settings.OLLAMA_HOST, settings.OLLAMA_MODEL)
    return QueryAgent(svc, llm)


def build_ingest_processor(settings: Settings) -> DocumentProcessor:
    qdrant = _qdrant(settings)
    sink = QdrantIndexSink(_embedder(settings), qdrant)
    return DocumentProcessor(
        PIIRedactor(),
        Deduplicator(),
        DocumentChunker(settings.CHUNK_SIZE, settings.CHUNK_OVERLAP),
        sink,
    )
