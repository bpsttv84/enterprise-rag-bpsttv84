"""LLM routing: simple -> local Ollama, complex -> Gemini API. # Lesson 6 — cost-aware routing"""
from typing import Literal

import structlog

from src.llm.prompt_builder import build_rag_prompt
from src.llm.types import LLMResponse

log = structlog.get_logger()

# Маркеры сложных (аналитических / multi-hop) запросов
COMPLEX_KEYWORDS = (
    "порівня",
    "проаналіз",
    "поясни чому",
    "чому ",
    "відмінност",
    "переваг",
    "недолік",
    "оціни",
    "аргумент",
)


class LLMRouter:
    def __init__(self, ollama_client, gemini_client, simple_max_len: int = 100) -> None:
        self._ollama = ollama_client
        self._gemini = gemini_client
        self._simple_max_len = simple_max_len

    def classify_complexity(self, query: str) -> Literal["simple", "complex"]:
        q = query.lower()
        if len(query) < self._simple_max_len and not any(k in q for k in COMPLEX_KEYWORDS):
            return "simple"
        return "complex"

    async def generate(
        self, query: str, context: str, department: str = "general"
    ) -> tuple[LLMResponse, str]:
        """Вернуть (ответ, complexity). Простые → Ollama (локально), сложные → Gemini API."""
        system, user = build_rag_prompt(query, context, department)
        complexity = self.classify_complexity(query)
        if complexity == "simple":
            resp = await self._ollama.generate(user, system)
        else:
            resp = await self._gemini.generate(user, system)
        log.info("llm_routed", complexity=complexity, model=resp.model)
        return resp, complexity
