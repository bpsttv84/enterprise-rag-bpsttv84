"""Context assembly + RAG prompt. # Lesson 7 — Lost in the Middle (Liu et al. 2023)"""

SEPARATOR = "\n\n---\n\n"


def lost_in_middle_order(chunks: list[str]) -> list[str]:
    """Самый релевантный (#1) — первым, второй (#2) — последним, остальные — в середине."""
    if len(chunks) <= 2:
        return list(chunks)
    first, second, *rest = chunks
    return [first, *rest, second]


def build_context(chunks: list[str]) -> str:
    """Собрать контекст из ранжированных чанков с lost-in-middle переупорядочением."""
    if not chunks:
        return ""
    return SEPARATOR.join(lost_in_middle_order(chunks))


def build_rag_prompt(query: str, context: str, department: str = "general") -> tuple[str, str]:
    """Вернуть (system_prompt, user_prompt) для RAG-генерации."""
    system = (
        "Ти — асистент бази знань компанії. Відповідай ВИКЛЮЧНО на основі наданого контексту. "
        "Якщо відповіді немає в контексті — чесно скажи, що інформації недостатньо. "
        "Не вигадуй фактів. Посилайся на джерела, де це доречно."
    )
    user = (
        f"Відділ: {department}\n\n"
        f"Контекст:\n{context}\n\n"
        f"Питання: {query}\n\n"
        f"Відповідь:"
    )
    return system, user
