#!/usr/bin/env python3
"""Apply and revert one-line RTL mutations for benchmark generation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Tuple


class InjectError(Exception):
    """Raised when a mutation cannot be applied or reverted safely."""


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def find_line_number(text: str, snippet: str) -> int:
    index = text.index(snippet)
    return text[:index].count("\n") + 1


def replace_once(path: Path, before: str, after: str) -> None:
    text = read_text(path)
    count = text.count(before)
    if count == 0:
        raise InjectError(f"Expected snippet not found in {path}")
    if count != 1:
        raise InjectError(f"Snippet not unique in {path} ({count} matches)")
    write_text(path, text.replace(before, after, 1))


def apply_mutation(repo_root: Path, spec: Dict[str, Any]) -> int:
    rtl_path = repo_root / spec["file"]
    replace_once(rtl_path, spec["original"], spec["mutated"])
    return find_line_number(read_text(rtl_path), spec["mutated"])


def revert_mutation(repo_root: Path, spec: Dict[str, Any]) -> None:
    rtl_path = repo_root / spec["file"]
    replace_once(rtl_path, spec["mutated"], spec["original"])


def load_bug_spec(path: Path) -> Dict[str, Any]:
    spec = json.loads(path.read_text(encoding="utf-8"))
    required = ("id", "block", "file", "original", "mutated", "workload", "gold")
    missing = [field for field in required if field not in spec]
    if missing:
        raise InjectError(f"{path}: missing required fields: {', '.join(missing)}")
    return spec


def assert_snippet_present(repo_root: Path, spec: Dict[str, Any], field: str) -> None:
    rtl_path = repo_root / spec["file"]
    snippet = spec[field]
    text = read_text(rtl_path)
    count = text.count(snippet)
    if count != 1:
        raise InjectError(
            f"{spec['id']}: expected exactly one {field} match in {rtl_path}, found {count}"
        )


def validate_spec_against_tree(repo_root: Path, spec: Dict[str, Any]) -> None:
    rtl_path = repo_root / spec["file"]
    if not rtl_path.is_file():
        raise InjectError(f"{spec['id']}: RTL file missing: {rtl_path}")
    assert_snippet_present(repo_root, spec, "original")


def mutation_pair(spec: Dict[str, Any]) -> Tuple[str, str]:
    return spec["original"], spec["mutated"]
