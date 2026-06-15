"""Query orchestration: retrieve -> context -> LLM router -> deterministic eval. # full RAG flow"""
import time
from dataclasses import dataclass, field

from src.llm.prompt_builder import build_context


@dataclass
class QueryAnswer:
    answer: str
    sources: list[dict] = field(default_factory=list)
    model_used: str = ""
    complexity: str = ""
    latency_ms: float = 0.0
    deterministic_passed: bool | None = None


class QueryService:
    """Полный online-поток ответа. Компоненты инъектируются (тестируется на фейках)."""

    def __init__(self, retriever, router, evaluator=None) -> None:
        self._retriever = retriever
        self._router = router
        self._evaluator = evaluator

    async def answer(self, query: str, department: str = "general") -> QueryAnswer:
        t0 = time.perf_counter()
        chunks = self._retriever.retrieve(query, department)
        context = build_context([c.text for c in chunks])
        resp, complexity = await self._router.generate(query, context, department)
        latency_ms = (time.perf_counter() - t0) * 1000

        passed = None
        if self._evaluator is not None:
            passed = self._evaluator.evaluate(resp.text, latency_ms).passed

        return QueryAnswer(
            answer=resp.text,
            sources=[{"chunk_id": c.chunk_id, "text": c.text, "score": c.score} for c in chunks],
            model_used=resp.model,
            complexity=complexity,
            latency_ms=latency_ms,
            deterministic_passed=passed,
        )
