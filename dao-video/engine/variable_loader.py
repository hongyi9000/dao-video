"""Variable Loader — 加载变量 JSON"""
import json
from pathlib import Path
from typing import Any


def load_variables(path: str | Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_variables_dict(data: dict[str, Any]) -> dict[str, Any]:
    return dict(data)
