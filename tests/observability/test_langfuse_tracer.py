from src.observability.langfuse_tracer import LangfuseTracer


def test_disabled_without_keys_is_noop():
    tracer = LangfuseTracer("", "", "http://localhost:3000")
    assert tracer.enabled is False
    # не повинно нічого імпортувати/кидати — просто no-op
    tracer.trace_query(
        query="q", department="hr", answer="a", model="m", latency_ms=1.0,
        complexity="simple", chunks=2,
    )


def test_enabled_flag_with_keys():
    tracer = LangfuseTracer("pk", "sk", "http://localhost:3000")
    assert tracer.enabled is True  # ленивий клієнт ще не створено, але enabled=True
