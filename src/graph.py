import os
import sqlite3
import time
from pathlib import Path
from typing import Optional, TypedDict

import streamlit as st
from google import genai
from google.genai import errors as genai_errors
from langgraph.graph import END, StateGraph

from src.sql_guard import is_safe_sql
from src.vector_store import SchemaRAG

DB_PATH = Path("data/ecommerce.db")
MODEL_NAME = "gemini-4-hydrogen"


def _init_genai_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        try:
            api_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
        except Exception:
            api_key = ""
    if api_key and not os.getenv("GEMINI_API_KEY"):
        os.environ["GEMINI_API_KEY"] = api_key
    return genai.Client()


client = _init_genai_client()
rag = SchemaRAG(persist_dir="./chroma_db")


def _generate_with_retry(
    prompt: str,
    model: str = MODEL_NAME,
    fallback_model: str | None = None,
    max_attempts: int = 4,
) -> str:
    models_to_try = [model] + (
        [fallback_model] if fallback_model and fallback_model != model else []
    )
    last_exc: Exception | None = None

    for current_model in models_to_try:
        for attempt in range(max_attempts):
            try:
                response = client.models.generate_content(
                    model=current_model,
                    contents=prompt,
                )
                return (response.text or "").strip()
            except genai_errors.APIError as exc:
                last_exc = exc
                status_code = getattr(exc, "code", None)
                if status_code in (429, 500, 503, 504) and attempt < max_attempts - 1:
                    sleep_seconds = 2 ** attempt
                    time.sleep(sleep_seconds)
                    continue
                break
            except Exception as exc:
                last_exc = exc
                if attempt < max_attempts - 1:
                    time.sleep(2 ** attempt)
                    continue
                break

    raise RuntimeError(f"Gemini API call failed after retries: {last_exc}") from last_exc


class AgentState(TypedDict):
    question: str
    schemas: str
    few_shots: str
    sql_query: str
    db_result: Optional[str]
    error: Optional[str]
    retries: int
    final_answer: str


def retrieve_node(state: AgentState) -> dict:
    schemas, few_shots = rag.retrieve_context(state["question"], k_tables=3, k_examples=2)
    return {
        "schemas": schemas,
        "few_shots": few_shots,
        "retries": 0,
        "error": None,
    }


def generate_sql_node(state: AgentState) -> dict:
    error_feedback = ""
    if state.get("error"):
        error_feedback = (
            f"\nPrevious SQL attempt:\n{state.get('sql_query', '')}\n"
            f"Error encountered:\n{state['error']}\n"
            "Fix the SQLite query so it runs cleanly and answers the question."
        )

    prompt = (
        "You are an expert SQLite data analyst.\n"
        "Generate ONLY a single read-only SQLite SELECT query. Do not use markdown code fences.\n\n"
        f"Relevant Table Schemas:\n{state['schemas']}\n\n"
        f"Similar Example Queries:\n{state['few_shots']}\n\n"
        f"User Question: {state['question']}"
        f"{error_feedback}\n"
        "SQL Query:"
    )

    raw_text = _generate_with_retry(prompt, model=MODEL_NAME)
    clean_sql = raw_text.replace("```sql", "").replace("```", "").strip()
    return {"sql_query": clean_sql}


def execute_sql_node(state: AgentState) -> dict:
    sql_query = state.get("sql_query", "")
    safe, reason = is_safe_sql(sql_query)
    if not safe:
        return {
            "error": f"Guardrail blocked query ({reason}). Rewrite as a safe SELECT query.",
            "retries": state.get("retries", 0) + 1,
        }

    if not DB_PATH.exists():
        return {
            "error": f"Database not found at '{DB_PATH}'. Run `python data/seed_db.py` first.",
            "retries": state.get("retries", 0) + 1,
        }

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(sql_query)
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        conn.close()

        preview_rows = rows[:50]
        result_text = (
            f"Columns: {columns}\n"
            f"Row count: {len(rows)} (showing up to 50)\n"
            f"Rows: {preview_rows}"
        )
        return {"db_result": result_text, "error": None}
    except Exception as exc:
        return {
            "error": str(exc),
            "retries": state.get("retries", 0) + 1,
        }


def synthesize_answer_node(state: AgentState) -> dict:
    if state.get("error"):
        return {
            "final_answer": (
                "I couldn't run a valid query after retrying. "
                f"Last error: {state['error']}"
            )
        }

    prompt = (
        "Answer the user's question concisely and accurately using only the SQL results below.\n"
        "Format numbers clearly and note if no rows were returned.\n\n"
        f"Question: {state['question']}\n"
        f"SQL Executed: {state.get('sql_query', '')}\n"
        f"Query Results:\n{state.get('db_result', '')}\n"
        "Answer:"
    )

    answer_text = _generate_with_retry(prompt, model=MODEL_NAME)
    return {"final_answer": answer_text}


def should_retry(state: AgentState) -> str:
    if state.get("error") and state.get("retries", 0) < 3:
        return "generate_sql"
    return "synthesize"


workflow = StateGraph(AgentState)
workflow.add_node("retrieve", retrieve_node)
workflow.add_node("generate_sql", generate_sql_node)
workflow.add_node("execute_sql", execute_sql_node)
workflow.add_node("synthesize", synthesize_answer_node)

workflow.set_entry_point("retrieve")
workflow.add_edge("retrieve", "generate_sql")
workflow.add_edge("generate_sql", "execute_sql")
workflow.add_conditional_edges(
    "execute_sql",
    should_retry,
    {
        "generate_sql": "generate_sql",
        "synthesize": "synthesize",
    },
)
workflow.add_edge("synthesize", END)

app_graph = workflow.compile()