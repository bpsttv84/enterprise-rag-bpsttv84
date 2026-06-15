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
    retrieved: int = 0
    deterministic: dict = field(default_factory=dict)


class QueryService:
    """Полный online-поток ответа. Компоненты инъектируются (тестируется на фейках)."""

    def __init__(self, retriever, router, evaluator=None, tracer=None) -> None:
        self._retriever = retriever
        self._router = router
        self._evaluator = evaluator
        self._tracer = tracer  # опційний LangfuseTracer (LLMOps observability)

    async def answer(self, query: str, department: str = "general") -> QueryAnswer:
        t0 = time.perf_counter()
        chunks = self._retriever.retrieve(query, department)
        context = build_context([c.text for c in chunks])
        resp, complexity = await self._router.generate(query, context, department)
        latency_ms = (time.perf_counter() - t0) * 1000

        if self._tracer is not None:
            self._tracer.trace_query(
                query=query, department=department, answer=resp.text,
                model=resp.model, latency_ms=latency_ms, complexity=complexity,
                chunks=len(chunks),
            )

        passed = None
        det_breakdown: dict = {}
        if self._evaluator is not None:
            det = self._evaluator.evaluate(resp.text, latency_ms)
            passed = det.passed
            det_breakdown = {
                "pii_leaked": det.pii_leaked,
                "latency_ok": det.latency_ok,
                "language_ok": det.language_ok,
                "format_ok": det.format_ok,
            }

        return QueryAnswer(
            answer=resp.text,
            sources=[
                {
                    "chunk_id": c.chunk_id,
                    "text": c.text,
                    "score": c.score,
                    "source_file": getattr(c, "source_file", ""),
                    "department": getattr(c, "department", ""),
                }
                for c in chunks
            ],
            model_used=resp.model,
            complexity=complexity,
            latency_ms=latency_ms,
            deterministic_passed=passed,
            retrieved=len(chunks),
            deterministic=det_breakdown,
        )
