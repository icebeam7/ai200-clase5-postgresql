"""Interfaz web local para búsqueda semántica y RAG usando servicios reales."""
import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.lab3_search import search
from src.lab4_rag import answer

st.set_page_config(page_title="AI-200 PostgreSQL RAG", page_icon="🔎")
st.title("PostgreSQL + pgvector + Microsoft Foundry")
st.caption("Demo real: embeddings, filtro SQL y generación aumentada por recuperación")
question = st.text_input("Pregunta", "¿Cómo mejora PgBouncer las conexiones?")
category = st.selectbox("Categoría", ["Todas", "database", "performance", "vector", "rag", "security"])
filter_value = None if category == "Todas" else category
mode = st.radio("Operación", ["Búsqueda semántica", "RAG con respuesta generada"], horizontal=True)
if st.button("Ejecutar", type="primary"):
    if not question.strip():
        st.warning("Introduce una pregunta")
    else:
        try:
            with st.spinner("Consultando PostgreSQL y Microsoft Foundry..."):
                results = search(question, filter_value, 5)
                response = answer(question, filter_value) if mode.startswith("RAG") else None
            if response is not None:
                st.subheader("Respuesta")
                st.write(response)
            st.subheader("Fragmentos recuperados")
            for title,content,cat,distance in results:
                with st.expander(f"{title} · {cat} · distancia={distance:.4f}"):
                    st.write(content)
            if not results:
                st.info("Sin resultados. Ejecuta primero la carga de embeddings.")
        except Exception as exc:
            st.error(f"Error al ejecutar: {type(exc).__name__}: {exc}")
