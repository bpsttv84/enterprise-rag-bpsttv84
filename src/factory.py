"""Сборка реальных компонентов из настроек (runtime wiring). Не юнит-тестируется — нужны сервисы."""
from qdrant_client import QdrantClient

from config import Settings
from src.embeddings.embedder import Embedder, GeminiEmbeddingBackend
from src.evaluation.deterministic import DeterministicEvaluator
from src.ingestion.orchestrator import DocumentProcessor
from src.llm.gemini_client import GeminiClient
from src.llm.ollama_client import OllamaClient
from src.llm.router import LLMRouter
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
    # Демо без Gemini-биллинга: генерация полностью на локальной Ollama (оба маршрута роутера).
    # Gemini generate_content требует платного плана → чтобы не ловить 429, complex тоже идёт в Ollama.
    ollama = OllamaClient(settings.OLLAMA_HOST, settings.OLLAMA_MODEL)
    router = LLMRouter(ollama, ollama, settings.SIMPLE_QUERY_MAX_LEN)
    return QueryService(retriever, router, DeterministicEvaluator())


def build_ingest_processor(settings: Settings) -> DocumentProcessor:
    qdrant = _qdrant(settings)
    sink = QdrantIndexSink(_embedder(settings), qdrant)
    return DocumentProcessor(
        PIIRedactor(),
        Deduplicator(),
        DocumentChunker(settings.CHUNK_SIZE, settings.CHUNK_OVERLAP),
        sink,
    )
