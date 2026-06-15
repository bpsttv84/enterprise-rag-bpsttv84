"""Embeddings via Gemini text-embedding-004 (768d). # Lesson 7 — embeddings + silent-truncation fix

Бэкенд инъектируется (Protocol), поэтому модуль импортируется без google-genai,
а тесты подставляют фейковый бэкенд. Реальный GeminiEmbeddingBackend импортирует SDK лениво.
"""
import time
from typing import Callable, Protocol

import structlog

log = structlog.get_logger()

# Gemini text-embedding-004 ~2048 токенов. Грубый предохранитель от silent truncation:
# обрезаем по символам (~4 символа/токен).
MAX_EMBED_CHARS = 8000


class EmbeddingBackend(Protocol):
    """Шов: способ получить векторы. Реальная реализация — GeminiEmbeddingBackend."""

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class GeminiEmbeddingBackend:
    """Реальный бэкенд на google-genai (импорт ленивый — только при первом вызове)."""

    def __init__(self, api_key: str, model: str) -> None:
        self._api_key = api_key
        self._model = model
        self._client = None

    def _ensure_client(self):
        if self._client is None:
            from google import genai  # ленивый импорт тяжёлого SDK

            self._client = genai.Client(api_key=self._api_key)
        return self._client

    def embed(self, texts: list[str]) -> list[list[float]]:
        client = self._ensure_client()
        out: list[list[float]] = []
        for t in texts:
            resp = client.models.embed_content(model=self._model, contents=t)
            out.append(list(resp.embeddings[0].values))
        return out


class Embedder:
    """Фасад: усечение + батч + retry с экспоненциальным backoff."""

    def __init__(
        self,
        backend: EmbeddingBackend,
        max_chars: int = MAX_EMBED_CHARS,
        retries: int = 3,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._backend = backend
        self._max_chars = max_chars
        self._retries = retries
        self._sleep = sleep

    def _truncate(self, text: str) -> str:
        if len(text) > self._max_chars:
            log.warning("embed_truncated", original=len(text), kept=self._max_chars)
            return text[: self._max_chars]
        return text

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        prepared = [self._truncate(t) for t in texts]
        last_exc: Exception | None = None
        for attempt in range(self._retries):
            try:
                return self._backend.embed(prepared)
            except Exception as exc:  # noqa: BLE001 — повторяем при сбое API
                last_exc = exc
                wait = 2.0**attempt
                log.warning("embed_retry", attempt=attempt + 1, wait=wait, error=str(exc))
                self._sleep(wait)
        raise RuntimeError(f"Embedding failed after {self._retries} attempts") from last_exc

    def embed_text(self, text: str) -> list[float]:
        return self.embed_batch([text])[0]
