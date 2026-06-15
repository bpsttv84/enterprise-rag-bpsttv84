"""Gemini API client (async wrapper). # Lesson 6 — closed-source frontier model

google-genai импортируется лениво. Для тестов клиент инъектируется. Конфиг передаём dict,
чтобы не тянуть google.genai.types в тестовом пути.
"""
import asyncio
import time

from src.llm.types import LLMResponse


class GeminiClient:
    def __init__(self, api_key: str, model: str, pro_model: str, client=None) -> None:
        self._api_key = api_key
        self._model = model
        self._pro_model = pro_model
        self._client = client

    def _ensure_client(self):
        if self._client is None:
            from google import genai  # ленивый тяжёлый импорт

            self._client = genai.Client(api_key=self._api_key)
        return self._client

    def _sync_generate(self, prompt: str, system: str, max_tokens: int, model: str) -> LLMResponse:
        t0 = time.perf_counter()
        client = self._ensure_client()
        resp = client.models.generate_content(
            model=model,
            contents=prompt,
            config={"system_instruction": system, "max_output_tokens": max_tokens},
        )
        return LLMResponse(
            text=getattr(resp, "text", "") or "",
            model=model,
            latency_ms=(time.perf_counter() - t0) * 1000,
        )

    async def generate(self, prompt: str, system: str = "", max_tokens: int = 1000) -> LLMResponse:
        return await asyncio.to_thread(self._sync_generate, prompt, system, max_tokens, self._model)

    async def generate_pro(self, prompt: str, system: str = "", max_tokens: int = 2000) -> LLMResponse:
        return await asyncio.to_thread(
            self._sync_generate, prompt, system, max_tokens, self._pro_model
        )
