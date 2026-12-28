"""JSON validation, formatting, and minification utilities."""

from __future__ import annotations

import json
from typing import Any


def parse_json(text: str) -> Any:
    """Parse JSON text and raise a concise ValueError on syntax errors."""
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc


def format_json(
    text: str,
    *,
    indent: int = 2,
    sort_keys: bool = False,
    compact: bool = False,
) -> str:
    """Validate and format (or minify) a JSON string."""
    if indent < 0:
        raise ValueError("Indent must be non-negative.")
    data = parse_json(text)
    if compact:
        return json.dumps(data, sort_keys=sort_keys, separators=(",", ":"), ensure_ascii=False)
    return json.dumps(data, indent=indent, sort_keys=sort_keys, ensure_ascii=False)
