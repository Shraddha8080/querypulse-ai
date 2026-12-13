import chromadb


class SchemaRAG:
    def __init__(self, persist_dir: str = "./chroma_db"):
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.schema_collection = self.client.get_or_create_collection(
            name="table_schemas",
            metadata={"description": "Database table descriptions and DDL"},
        )
        self.few_shot_collection = self.client.get_or_create_collection(
            name="few_shot_sql",
            metadata={"description": "Verified question and SQL pairs"},
        )

    def index_schemas(self, schemas: list[dict]) -> None:
        if not schemas:
            return
        self.schema_collection.upsert(
            ids=[str(s["table_name"]) for s in schemas],
            documents=[
                f"Table: {s['table_name']}\nDescription: {s['description']}\nDDL: {s['ddl']}"
                for s in schemas
            ],
            metadatas=[{"table_name": str(s["table_name"])} for s in schemas],
        )

    def index_few_shots(self, examples: list[dict]) -> None:
        if not examples:
            return
        self.few_shot_collection.upsert(
            ids=[str(ex["id"]) for ex in examples],
            documents=[str(ex["question"]) for ex in examples],
            metadatas=[{"sql": str(ex["sql"])} for ex in examples],
        )

    def retrieve_context(
        self, query: str, k_tables: int = 3, k_examples: int = 2
    ) -> tuple[str, str]:
        schema_count = self.schema_collection.count()
        few_shot_count = self.few_shot_collection.count()

        if schema_count > 0:
            tables = self.schema_collection.query(
                query_texts=[query],
                n_results=min(k_tables, schema_count),
            )
            retrieved_schemas = "\n\n".join(tables["documents"][0])
        else:
            retrieved_schemas = ""

        if few_shot_count > 0:
            examples = self.few_shot_collection.query(
                query_texts=[query],
                n_results=min(k_examples, few_shot_count),
            )
            retrieved_examples = "\n".join(
                f"Q: {q}\nSQL: {m.get('sql', '')}"
                for q, m in zip(examples["documents"][0], examples["metadatas"][0])
            )
        else:
            retrieved_examples = ""

        return retrieved_schemas, retrieved_examples
    
    def add_verified_few_shot(
        self,
        question: str,
        sql: str,
        persist_json_path: str | None = "data/few_shots.json",
    ) -> str:
        import hashlib
        import json
        from pathlib import Path

        clean_q = question.strip()
        clean_sql = sql.strip()
        doc_id = "fb-" + hashlib.md5(f"{clean_q}||{clean_sql}".encode("utf-8")).hexdigest()[:10]

        self.few_shot_collection.upsert(
            ids=[doc_id],
            documents=[clean_q],
            metadatas=[{"sql": clean_sql, "source": "user_feedback"}],
        )

        if persist_json_path:
            json_file = Path(persist_json_path)
            existing = []
            if json_file.exists():
                with json_file.open("r", encoding="utf-8") as f:
                    existing = json.load(f)
            if not any(item.get("id") == doc_id for item in existing):
                existing.append(
                    {
                        "id": doc_id,
                        "question": clean_q,
                        "sql": clean_sql,
                        "source": "user_feedback",
                    }
                )
                with json_file.open("w", encoding="utf-8") as f:
                    json.dump(existing, f, indent=2)

        return doc_id