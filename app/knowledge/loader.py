import json
from pathlib import Path

from app.knowledge.models import Document, Identity


ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"


def load_documents() -> list[Document]:
    path = DATA_DIR / "knowledge.jsonl"

    with path.open(encoding="utf-8") as file:
        return [
            Document.model_validate_json(line)
            for line in file
            if line.strip()
        ]


def load_identities() -> dict[str, Identity]:
    path = DATA_DIR / "service_state.json"

    with path.open(encoding="utf-8") as file:
        state = json.load(file)

    return {
        item["user_id"]: Identity.model_validate(item)
        for item in state["identities"]
    }