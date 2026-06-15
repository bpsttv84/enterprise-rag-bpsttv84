"""Streamlit demo UI for the study RAG. Запуск: streamlit run ui/app.py"""
import os

import httpx
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Корпоративний RAG (навчальний)", layout="wide")
st.title("📚 Корпоративний RAG — асистент бази знань")

with st.sidebar:
    st.header("Налаштування")
    department = st.selectbox("Відділ", ["general", "hr", "legal", "engineering"])
    show_sources = st.checkbox("Показувати джерела", value=True)
    show_metrics = st.checkbox("Показувати метрики", value=True)
    st.caption(f"API: {API_URL}")

query = st.text_area("Ваше питання", placeholder="Напр.: який порядок оформлення відпустки?")

if st.button("Запитати", type="primary") and query.strip():
    with st.spinner("Шукаю відповідь..."):
        try:
            resp = httpx.post(
                f"{API_URL}/api/v1/query",
                json={"query": query, "department": department},
                timeout=120,
            )
            resp.raise_for_status()
            data = resp.json()

            st.markdown("### Відповідь")
            st.write(data["answer"])

            if show_metrics:
                c1, c2, c3 = st.columns(3)
                c1.metric("Модель", data["model_used"])
                c2.metric("Складність", data["complexity"])
                c3.metric("Латентність, мс", round(data["latency_ms"], 1))

            if show_sources and data.get("sources"):
                with st.expander(f"Джерела ({len(data['sources'])})"):
                    for s in data["sources"]:
                        st.markdown(f"**{s['chunk_id']}** · score {round(s['score'], 3)}")
                        st.caption(s["text"][:500])
        except Exception as exc:  # noqa: BLE001
            st.error(f"Помилка запиту: {exc}")
