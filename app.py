import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from src.graph import app_graph
from src.vector_store import SchemaRAG

DB_PATH = Path("data/ecommerce.db")

st.set_page_config(page_title="QueryPulse AI", page_icon="⚡", layout="wide")
st.title("⚡ QueryPulse AI")
st.caption(
    "Natural-language database intelligence powered by Schema RAG, "
    "LangGraph self-correction, read-only SQL guardrails, and live feedback learning."
)

if "rag" not in st.session_state:
    st.session_state.rag = SchemaRAG(persist_dir="./chroma_db")

if "messages" not in st.session_state:
    st.session_state.messages = []


def _render_message(msg: dict, idx: int) -> None:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

        if msg.get("sql"):
            with st.expander("Inspect Generated SQL & Retries"):
                st.code(msg["sql"], language="sql")
                st.caption(f"Self-correction retries: {msg.get('retries', 0)}")

        df = msg.get("df")
        if isinstance(df, pd.DataFrame) and not df.empty:
            st.dataframe(df, width="stretch")
            num_cols = df.select_dtypes(include="number").columns.tolist()
            cat_cols = df.select_dtypes(exclude="number").columns.tolist()
            if cat_cols and num_cols and len(df) > 1:
                fig = px.bar(
                    df.head(15),
                    x=cat_cols[0],
                    y=num_cols[0],
                    title=f"{num_cols[0]} by {cat_cols[0]}",
                )
                st.plotly_chart(fig, width="stretch")

        if msg["role"] == "assistant" and msg.get("sql") and not msg.get("had_error"):
            col1, col2, col3 = st.columns([1, 1, 8])
            current_fb = msg.get("feedback")

            with col1:
                if st.button("👍", key=f"up_{idx}", disabled=(current_fb == "up")):
                    doc_id = st.session_state.rag.add_verified_few_shot(
                        question=msg.get("question", ""),
                        sql=msg["sql"],
                    )
                    st.session_state.messages[idx]["feedback"] = "up"
                    st.session_state.messages[idx]["few_shot_id"] = doc_id
                    st.rerun()

            with col2:
                if st.button("👎", key=f"down_{idx}", disabled=(current_fb == "down")):
                    st.session_state.messages[idx]["feedback"] = "down"
                    st.rerun()

            with col3:
                if current_fb == "up":
                    st.success(f"Saved to ChromaDB few-shot memory (`{msg.get('few_shot_id', '')}`).")
                elif current_fb == "down":
                    st.warning("Marked as needs improvement — consider adding a corrected pair to `data/few_shots.json`.")


for i, message in enumerate(st.session_state.messages):
    _render_message(message, i)

if prompt := st.chat_input(
    "Ask a question about orders, revenue, customers, products, or payments...",
    key="main_chat_input",
):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.spinner("Retrieving relevant schemas, generating SQL, and querying the database..."):
        result = app_graph.invoke({"question": prompt})
        answer_text = result.get("final_answer", "No response generated.")
        sql_query = result.get("sql_query", "")
        retries = result.get("retries", 0)
        had_error = bool(result.get("error"))

        df = pd.DataFrame()
        if not had_error and sql_query and DB_PATH.exists():
            try:
                conn = sqlite3.connect(DB_PATH)
                df = pd.read_sql_query(sql_query, conn)
                conn.close()
            except Exception:
                df = pd.DataFrame()

    assistant_msg = {
        "role": "assistant",
        "question": prompt,
        "content": answer_text,
        "sql": sql_query,
        "retries": retries,
        "had_error": had_error,
        "df": df,
        "feedback": None,
    }
    st.session_state.messages.append(assistant_msg)
    st.rerun()