from src.llm.prompt_builder import build_context, build_rag_prompt, lost_in_middle_order


def test_lost_in_middle_order():
    assert lost_in_middle_order(["1", "2", "3", "4", "5"]) == ["1", "3", "4", "5", "2"]


def test_lost_in_middle_short_unchanged():
    assert lost_in_middle_order(["1", "2"]) == ["1", "2"]
    assert lost_in_middle_order(["1"]) == ["1"]


def test_build_context_uses_separator_and_order():
    ctx = build_context(["A", "B", "C"])
    assert ctx == "A\n\n---\n\nC\n\n---\n\nB"


def test_build_context_empty():
    assert build_context([]) == ""


def test_build_rag_prompt():
    system, user = build_rag_prompt("Що таке RAG?", "контекст тут", "engineering")
    assert "ВИКЛЮЧНО" in system  # инструкция отвечать только по контексту
    assert "Що таке RAG?" in user
    assert "engineering" in user
    assert "контекст тут" in user
