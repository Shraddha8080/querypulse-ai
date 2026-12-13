import json
from pathlib import Path
from src.vector_store import SchemaRAG

SCHEMAS_PATH = Path("data/schema_descriptions.json")
FEW_SHOTS_PATH = Path("data/few_shots.json")


def build_index(persist_dir: str = "./chroma_db") -> None:
    with SCHEMAS_PATH.open("r", encoding="utf-8") as f:
        schemas = json.load(f)

    with FEW_SHOTS_PATH.open("r", encoding="utf-8") as f:
        few_shots = json.load(f)

    rag = SchemaRAG(persist_dir=persist_dir)
    rag.index_schemas(schemas)
    rag.index_few_shots(few_shots)
    print(f"Indexed {len(schemas)} table schemas and {len(few_shots)} few-shot examples into '{persist_dir}'.")


if __name__ == "__main__":
    build_index()