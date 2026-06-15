"""Прогон evaluation-набора: ответы + LLM-as-a-Judge + лог в MLflow. Запуск:
    python scripts/run_evaluation.py
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import get_settings  # noqa: E402
from src.evaluation.llm_judge import LLMJudge  # noqa: E402
from src.evaluation.mlflow_tracker import MLflowTracker  # noqa: E402
from src.factory import build_query_service  # noqa: E402
from src.llm.gemini_client import GeminiClient  # noqa: E402

QUESTIONS = [
    "що таке RAG система?",
    "який порядок оформлення відпустки?",
    "порівняй переваги та недоліки гібридного пошуку",
    "поясни чому reranking покращує якість відповідей",
    "які формати документів підтримує система?",
]


async def main() -> None:
    s = get_settings()
    svc = build_query_service(s)
    gemini = GeminiClient(s.GEMINI_API_KEY, s.GEMINI_LLM_MODEL, s.GEMINI_PRO_MODEL)
    judge = LLMJudge(gemini.generate_pro)
    tracker = MLflowTracker(s.MLFLOW_TRACKING_URI, enabled=True)

    print(f"{'query':40} | score | model | lat(ms) | det")
    for q in QUESTIONS:
        ans = await svc.answer(q, "general")
        ctx = " ".join(src["text"] for src in ans.sources)
        jr = await judge.judge(q, ans.answer, ctx)
        print(
            f"{q[:40]:40} | {jr.total_score:>5} | {ans.model_used} | "
            f"{ans.latency_ms:7.0f} | {ans.deterministic_passed}"
        )
        tracker.log_run(
            run_name=q[:30],
            params={"model": ans.model_used, "complexity": ans.complexity,
                    "embedding_model": s.EMBEDDING_MODEL},
            metrics={"judge_score": float(jr.total_score), "latency_ms": ans.latency_ms},
            tags={"embedding_model": s.EMBEDDING_MODEL},
        )


if __name__ == "__main__":
    asyncio.run(main())
