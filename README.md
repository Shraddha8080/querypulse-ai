# ⚡ QueryPulse AI — Schema-Aware Text-to-SQL RAG Assistant

**QueryPulse AI** is an end-to-end Generative AI data analytics assistant that translates plain-English business questions into safe, executable SQL queries, interactive data tables, and visual charts.

Instead of dumping full database schemas into every LLM prompt, QueryPulse AI uses **Retrieval-Augmented Generation (RAG)** over table DDLs, column business definitions, and verified few-shot SQL examples—paired with a **LangGraph self-correction loop** and **read-only AST security guardrails**.

---

## Key Features
- **Schema & Few-Shot RAG (`ChromaDB`):** Retrieves only the top-$k$ relevant table schemas and past SQL examples per question, keeping prompts focused and scalable for multi-table databases.
- **Self-Correcting Agent Workflow (`LangGraph` + `Gemini`):** Automatically captures SQLite execution errors and regenerates broken queries (up to 3 retries) before presenting results.
- **Read-Only SQL Guardrails (`sqlparse`):** Parses generated queries prior to execution to enforce `SELECT`-only operations and block mutating keywords (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`).
- **Interactive Analytics & Auto-Charts (`Streamlit` + `Pandas` + `Plotly`):** Displays structured result tables, dynamically generates bar charts for categorical/numeric outputs, and exposes an expandable SQL & retry inspector.
- **Continuous Feedback Learning:** Upvoting (👍) a response indexes the verified `(Question, SQL)` pair directly into ChromaDB's few-shot memory.
- **Automated Evaluation Harness (`eval/evaluate.py`):** Benchmarks generated SQL against a golden dataset of ground-truth queries to track **Execution Accuracy (%)**.

---

## Tech Stack
- **Language:** Python 3.11+
- **LLM & SDK:** Google Gemini API (`google-genai`)
- **Agent Orchestration:** LangGraph
- **Vector Store:** ChromaDB
- **Database:** SQLite (`data/ecommerce.db`)
- **SQL Security:** `sqlparse`
- **Frontend & Visualization:** Streamlit, Pandas, Plotly

---

## Project Structure
```text
querypulse-ai/
├── data/
│   ├── seed_db.py                 # Generates relational SQLite e-commerce database
│   ├── schema_descriptions.json   # Table DDLs & business column descriptions
│   └── few_shots.json             # Verified question-to-SQL examples
├── src/
│   ├── vector_store.py            # ChromaDB schema & few-shot indexing/retrieval
│   ├── build_index.py             # Populates vector store from JSON metadata
│   ├── sql_guard.py               # Read-only SQL AST validator
│   └── graph.py                   # LangGraph state machine & self-correction loop
├── eval/
│   ├── golden_queries.json        # Ground-truth benchmark dataset
│   └── evaluate.py                # Automated Execution Accuracy evaluator
├── app.py                         # Streamlit web application
└── requirements.txt