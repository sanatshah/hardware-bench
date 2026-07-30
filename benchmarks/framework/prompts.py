"""Prompt template loading and rendering."""

from __future__ import annotations

from pathlib import Path


def load_template(path: Path) -> str:
    if not path.is_file():
        raise RuntimeError(f"Prompt template not found: {path}")
    return path.read_text(encoding="utf-8")


def render_template(template: str, **context: str) -> str:
    return template.format(**context)
