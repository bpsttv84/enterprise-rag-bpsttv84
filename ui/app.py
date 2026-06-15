"""Streamlit demo UI for the study RAG. Запуск: streamlit run ui/app.py"""
import os
import time

import httpx
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Корпоративний RAG (навчальний)", layout="wide")
st.title("📚 Корпоративний RAG — асистент бази знань")


def fetch_stats() -> dict | None:
    try:
        r = httpx.get(f"{API_URL}/api/v1/stats", timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception:  # noqa: BLE001
        return None


# ─────────────────────────── Статус системи ───────────────────────────
stats = fetch_stats()
st.subheader("Стан системи")
s1, s2, s3, s4 = st.columns(4)
if stats:
    s1.metric("📦 Чанків у Qdrant", stats.get("points", "—"))
    s2.metric("🧬 Embeddings", stats.get("embedding_model", "—"))
    s3.metric("🤖 LLM (локально)", stats.get("llm_model", "—"))
    s4.metric("📐 Розмірність", stats.get("embedding_dim", "—"))
    st.caption(f"Колекція: `{stats.get('collection')}` · API: {API_URL}")
else:
    st.warning(f"API недоступний на {API_URL}. Запусти uvicorn (порт 8000).")

st.divider()

# ─────────────────────────── Sidebar: налаштування + завантаження ───────────────────────────
with st.sidebar:
    st.header("⚙️ Налаштування запиту")
    department = st.selectbox("Відділ (namespace)", ["general", "hr", "legal", "engineering", "finance"])
    show_sources = st.checkbox("Показувати джерела", value=True)
    show_metrics = st.checkbox("Показувати метрики", value=True)

    st.divider()
    st.header("📤 Завантаження документів")
    up_department = st.selectbox(
        "Відділ для нових документів",
        ["general", "hr", "legal", "engineering", "finance"],
        index=4,
        key="up_dep",
    )
    up_strategy = st.selectbox("Стратегія chunking", ["recursive", "fixed", "semantic"], key="up_strat")
    uploaded = st.file_uploader(
        "PDF / DOCX / TXT (можна кілька)",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
    )
    if st.button("Проіндексувати", type="secondary") and uploaded:
        with st.status("Індексація…", expanded=True) as status:
            tot_chunks = tot_pii = tot_dup = 0
            for f in uploaded:
                st.write(f"📄 {f.name} — завантаження…")
                try:
                    r = httpx.post(
                        f"{API_URL}/api/v1/ingest/file",
                        files={"file": (f.name, f.getvalue())},
                        data={"department": up_department, "strategy": up_strategy},
                        timeout=180,
                    )
                    r.raise_for_status()
                    d = r.json()
                    tot_chunks += d.get("chunks_produced", 0)
                    tot_pii += d.get("pii_found", 0)
                    tot_dup += int(d.get("duplicate_skipped", False))
                    flag = "♻️ дубль" if d.get("duplicate_skipped") else f"✅ чанків: {d.get('chunks_produced')}"
                    st.write(f"   {flag} · PII знеособлено: {d.get('pii_found')}")
                except Exception as exc:  # noqa: BLE001
                    st.write(f"   ❌ помилка: {exc}")
            status.update(
                label=f"Готово: чанків +{tot_chunks}, PII {tot_pii}, дублів {tot_dup}",
                state="complete",
            )
        st.toast("Документи проіндексовано — онови сторінку для оновлення лічильника")

    st.caption(f"API: {API_URL}")

# ─────────────────────────── Запит ───────────────────────────
query = st.text_area("Ваше питання", placeholder="Напр.: який порядок оформлення відрядження?")

if st.button("Запитати", type="primary") and query.strip():
    # Видимість етапів конвеєра — користувач бачить, що відбувається
    with st.status("Обробка запиту…", expanded=True) as status:
        st.write("① Embedding запиту (Gemini)…")
        st.write("② Гібридний пошук: dense (Qdrant) + sparse (BM25)…")
        st.write("③ Злиття RRF → переранжування BGE (top-5)…")
        st.write("④ Генерація відповіді (llama3.1:8b на RTX 3090)…")
        t0 = time.time()
        try:
            resp = httpx.post(
                f"{API_URL}/api/v1/query",
                json={"query": query, "department": department},
                timeout=180,
            )
            resp.raise_for_status()
            data = resp.json()
            status.update(label=f"Готово за {round(time.time() - t0, 1)} с", state="complete")
        except Exception as exc:  # noqa: BLE001
            status.update(label="Помилка запиту", state="error")
            st.error(f"Помилка запиту: {exc}")
            st.stop()

    st.markdown("### 💬 Відповідь")
    st.write(data["answer"])

    if show_metrics:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("🤖 Модель", data["model_used"])
        c2.metric("🧭 Складність", data["complexity"])
        c3.metric("⏱️ Латентність, мс", round(data["latency_ms"]))
        c4.metric("🔎 Знайдено чанків", data.get("retrieved", len(data.get("sources", []))))

        det = data.get("deterministic") or {}
        passed = data.get("deterministic_passed")
        st.markdown("#### Deterministic-перевірки")
        d1, d2, d3, d4, d5 = st.columns(5)
        def _badge(col, label, ok):
            col.markdown(f"**{label}**")
            col.markdown("✅ ОК" if ok else "⚠️ні")
        _badge(d1, "Без PII", not det.get("pii_leaked", False))
        _badge(d2, "Латентність", det.get("latency_ok", False))
        _badge(d3, "Мова (uk)", det.get("language_ok", False))
        _badge(d4, "Формат", det.get("format_ok", False))
        _badge(d5, "Підсумок", bool(passed))
        if det and not det.get("latency_ok", True):
            st.caption("ℹ️ Латентність > 5 c — холодний старт (мережевий embed + reranker на CPU + перша генерація). Не показник якості відповіді.")

    if show_sources and data.get("sources"):
        st.markdown("#### 📚 Джерела (на чому ґрунтується відповідь)")
        for i, s in enumerate(data["sources"], 1):
            raw = s.get("source_file") or s.get("chunk_id", "")
            doc = raw.replace("\\", "/").split("/")[-1] or "документ"
            dep = s.get("department", "")
            dep_tag = f" · {dep}" if dep else ""
            with st.expander(f"#{i} · 📄 {doc}{dep_tag} · score {round(s['score'], 3)}"):
                st.caption(f"chunk_id: {s.get('chunk_id', '')}")
                st.write(s["text"])
