"""Golden-set оцінка: прогін еталонних питань через RAG + метрики + лог у MLflow.

Метрики на питання: judge_score (LLM-as-Judge 0-10), fact_coverage, retrieval_hit,
deterministic_passed, latency_ms. Агрегати — у MLflow та у зведенні.

Передумова: корпус заповнено (`python scripts/seed_corpus.py`).
Запуск: python scripts/run_golden_eval.py
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import get_settings  # noqa: E402
from src.evaluation.deterministic import DeterministicEvaluator  # noqa: E402
from src.evaluation.golden import fact_coverage, load_golden_set, retrieval_hit  # noqa: E402
from src.evaluation.llm_judge import LLMJudge  # noqa: E402
from src.evaluation.mlflow_tracker import MLflowTracker  # noqa: E402
from src.factory import build_judge_generate, build_query_service  # noqa: E402

GOLDEN_PATH = "data/golden_set.json"


async def main() -> None:
    s = get_settings()
    svc = build_query_service(s)
    judge = LLMJudge(build_judge_generate(s))
    det = DeterministicEvaluator()
    tracker = MLflowTracker(s.MLFLOW_TRACKING_URI, enabled=True)
    cases = load_golden_set(GOLDEN_PATH)

    rows = []
    agg = {"judge": 0.0, "facts": 0.0, "recall": 0.0, "det": 0.0, "lat": 0.0}
    print(f"{'id':8} | {'dept':11} | judge | facts | recall | det | lat(ms)")
    print("-" * 70)
    for c in cases:
        ans = await svc.answer(c.question, c.department)
        ctx = " ".join(src["text"] for src in ans.sources)
        jr = await judge.judge(c.question, ans.answer, ctx)
        fc = fact_coverage(ans.answer, c.expected_facts)
        rh = retrieval_hit(ans.sources, c.expected_source)
        dp = bool(ans.deterministic_passed)

        agg["judge"] += jr.total_score
        agg["facts"] += fc
        agg["recall"] += int(rh)
        agg["det"] += int(dp)
        agg["lat"] += ans.latency_ms
        rows.append((c, jr, fc, rh, dp, ans))
        print(f"{c.id:8} | {c.department:11} | {jr.total_score:>5} | {fc:5.2f} | {str(rh):>6} | {str(dp):>3} | {ans.latency_ms:7.0f}")

        tracker.log_run(
            run_name=f"golden-{c.id}",
            params={"department": c.department, "model": ans.model_used,
                    "embedding_model": s.EMBEDDING_MODEL},
            metrics={"judge_score": float(jr.total_score), "fact_coverage": fc,
                     "retrieval_hit": float(rh), "latency_ms": ans.latency_ms},
            tags={"suite": "golden", "case": c.id},
        )

    n = len(cases)
    print("-" * 70)
    print(
        f"AGGREGATE (n={n}): judge={agg['judge']/n:.2f}/10  fact_coverage={agg['facts']/n:.2f}  "
        f"retrieval_recall={agg['recall']/n:.2f}  det_pass={agg['det']/n:.2f}  avg_lat={agg['lat']/n:.0f}ms"
    )
    tracker.log_run(
        run_name="golden-AGGREGATE",
        params={"n_cases": n, "embedding_model": s.EMBEDDING_MODEL, "llm": s.OLLAMA_MODEL},
        metrics={"avg_judge_score": agg["judge"] / n, "avg_fact_coverage": agg["facts"] / n,
                 "retrieval_recall": agg["recall"] / n, "det_pass_rate": agg["det"] / n,
                 "avg_latency_ms": agg["lat"] / n},
        tags={"suite": "golden"},
    )


if __name__ == "__main__":
    asyncio.run(main())
