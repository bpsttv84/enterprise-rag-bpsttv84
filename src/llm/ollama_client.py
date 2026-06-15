"""Ollama local LLM client (async via httpx). # Lesson 6 — local open-source LLM"""
import time

import httpx
import structlog

from src.llm.types import LLMResponse

log = structlog.get_logger()


class OllamaClient:
    def __init__(self, host: str, model: str, client: httpx.AsyncClient | None = None) -> None:
        self._host = host.rstrip("/")
        self._model = model
        self._client = client or httpx.AsyncClient(timeout=120.0)

    async def generate(self, prompt: str, system: str = "", max_tokens: int = 1000) -> LLMResponse:
        t0 = time.perf_counter()
        resp = await self._client.post(
            f"{self._host}/api/generate",
            json={
                "model": self._model,
                "prompt": prompt,
                "system": system,
                "stream": False,
                "options": {"num_predict": max_tokens},
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return LLMResponse(
            text=data.get("response", ""),
            model=self._model,
            tokens_used=int(data.get("eval_count", 0)),
            latency_ms=(time.perf_counter() - t0) * 1000,
        )

    async def health_check(self) -> bool:
        try:
            r = await self._client.get(f"{self._host}/api/tags")
            return r.status_code == 200
        except Exception as exc:  # noqa: BLE001
            log.warning("ollama_unreachable", error=str(exc))
            return False
