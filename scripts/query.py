"""CLI для запиту до RAG (без UI). Запуск:
    python scripts/query.py "Скільки днів відпустки?" --department hr
    python scripts/query.py "Порівняй відпустки HR та інженерів" --agent --department general
"""
import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import get_settings  # noqa: E402
from src.factory import build_query_agent, build_query_service  # noqa: E402


async def main() -> None:
    ap = argparse.ArgumentParser(description="Запит до Enterprise RAG")
    ap.add_argument("query", help="питання")
    ap.add_argument("--department", default="general")
    ap.add_argument("--agent", action="store_true", help="agentic RAG (decomposition + self-reflection)")
    args = ap.parse_args()

    s = get_settings()
    if args.agent:
        agent = build_query_agent(s)
        res = await agent.run(args.query, args.department)
        print("\n=== ВІДПОВІДЬ (agentic) ===")
        print(res.answer)
        print(f"\ncomplex={res.is_complex}  reflection={res.reflection_score:.2f}  model={res.model_used}")
        if res.sub_queries:
            print("підпитання:", res.sub_queries)
        print(f"джерел: {len(res.sources)}")
    else:
        svc = build_query_service(s)
        res = await svc.answer(args.query, args.department)
        print("\n=== ВІДПОВІДЬ ===")
        print(res.answer)
        print(f"\nmodel={res.model_used}  complexity={res.complexity}  latency={res.latency_ms:.0f}ms")
        print(f"retrieved={res.retrieved}  deterministic={res.deterministic}")
        for s_ in res.sources:
            doc = (s_.get("source_file") or s_.get("chunk_id", "")).replace("\\", "/").split("/")[-1]
            print(f"  - {doc} · {s_.get('department', '')} · score {s_['score']:.3f}")


if __name__ == "__main__":
    asyncio.run(main())
