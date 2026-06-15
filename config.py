"""Централизованная конфигурация через pydantic-settings. # Lesson — config via pydantic Settings"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # --- Gemini (embeddings + LLM API) ---
    GEMINI_API_KEY: str = ""
    GEMINI_LLM_MODEL: str = "gemini-2.0-flash"
    GEMINI_PRO_MODEL: str = "gemini-2.5-pro"
    # text-embedding-004 виведено з ладу Google → актуальна модель gemini-embedding-001 (3072d)
    EMBEDDING_MODEL: str = "gemini-embedding-001"
    EMBEDDING_DIM: int = 3072

    # --- Qdrant ---
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    COLLECTION_NAME: str = "enterprise_docs_gemini_emb001_v1"

    # --- Ollama (локальная LLM). RTX 3090 24GB: llama3.1:8b комфортно, можно крупнее ---
    OLLAMA_HOST: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"

    # --- Chunking ---
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 64

    # --- Retrieval ---
    TOP_K_DENSE: int = 50
    TOP_K_SPARSE: int = 50
    TOP_K_RERANK: int = 5
    RRF_K: int = 60

    # --- Reranker (мультиязычный) ---
    RERANKER_MODEL: str = "BAAI/bge-reranker-v2-m3"

    # --- Routing ---
    SIMPLE_QUERY_MAX_LEN: int = 100
    # Генерація: гібридний роутер (Ollama для простих / Gemini для складних).
    # FORCE_LOCAL_LLM=true → ВСЯ генерація локально (Ollama). Дозволяє запуск без платного
    # плану Gemini (generate_content потребує біллінгу). Embeddings однаково через Gemini.
    FORCE_LOCAL_LLM: bool = True

    # --- Langfuse (LLMOps observability, опційно). Без ключів — трасування вимкнено. ---
    LANGFUSE_PUBLIC_KEY: str = ""
    LANGFUSE_SECRET_KEY: str = ""
    LANGFUSE_HOST: str = "http://localhost:3000"

    # --- MLflow ---
    MLFLOW_TRACKING_URI: str = "http://localhost:5000"


def get_settings() -> Settings:
    return Settings()
