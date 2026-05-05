import json
from pathlib import Path

CONTENT_FILE = Path("content.json")


def load_json() -> list:
    if not CONTENT_FILE.exists() or CONTENT_FILE.stat().st_size == 0:
        return []
    with CONTENT_FILE.open("r") as f:
        return json.load(f)


def write_to_json(role: str, text: str) -> None:
    history = load_json()
    history.append({"role": role, "message": text})
    with CONTENT_FILE.open("w") as f:
        json.dump(history, f, indent=4)

def clear_json() -> None:
    with CONTENT_FILE.open("w") as f:
        json.dump([], f, indent=4)
