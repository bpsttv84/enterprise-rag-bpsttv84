"""LLMOps observability через Langfuse. # Lesson 12 — трасування кожного RAG-запиту.

Безпечний за замовчуванням: без ключів (або без встановленого langfuse) — повний no-op,
ніколи не валить пайплайн. Реальний клієнт langfuse імпортується ліниво.
"""
import structlog

log = structlog.get_logger()


class LangfuseTracer:
    """Трасування RAG-запитів. enabled тільки якщо задані ключі та доступний langfuse."""

    def __init__(self, public_key: str = "", secret_key: str = "", host: str = "") -> None:
        self._pk = public_key
        self._sk = secret_key
        self._host = host
        self._enabled = bool(public_key and secret_key)
        self._client = None

    @property
    def enabled(self) -> bool:
        return self._enabled

    def _client_or_none(self):
        if not self._enabled:
            return None
        if self._client is None:
            try:
                from langfuse import Langfuse  # ленивий імпорт опційної залежності

                self._client = Langfuse(
                    public_key=self._pk, secret_key=self._sk, host=self._host
                )
            except Exception as exc:  # noqa: BLE001 — немає пакета/невірні ключі → вимикаємось
                log.warning("langfuse_init_failed", error=str(exc))
                self._enabled = False
                return None
        return self._client

    def trace_query(
        self,
        *,
        query: str,
        department: str,
        answer: str,
        model: str,
        latency_ms: float,
        complexity: str = "",
        chunks: int = 0,
    ) -> None:
        """Залогувати трейс одного запиту (no-op, якщо вимкнено)."""
        client = self._client_or_none()
        if client is None:
            return
        try:
            client.trace(
                name="rag_query",
                input=query,
                output=answer,
                metadata={
                    "department": department,
                    "model": model,
                    "latency_ms": latency_ms,
                    "complexity": complexity,
                    "chunks_retrieved": chunks,
                },
            )
        except Exception as exc:  # noqa: BLE001 — трасування не повинно ламати відповідь
            log.warning("langfuse_trace_failed", error=str(exc))
