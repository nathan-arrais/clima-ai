from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .settings import DATA_DIR


def load_json(name: str) -> dict[str, Any]:
    path = DATA_DIR / name
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict):
        raise ValueError(f"Arquivo {path} deve conter um objeto JSON.")
    return data


def load_jsonl(name: str) -> list[dict[str, Any]]:
    path = DATA_DIR / name
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            payload = json.loads(line)
            if not isinstance(payload, dict):
                raise ValueError(f"Linha {line_number} de {path} deve conter um objeto JSON.")
            rows.append(payload)
    return rows


def load_text_if_exists(path: Path) -> str | None:
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8")
