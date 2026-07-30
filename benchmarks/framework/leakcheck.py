"""Detect context leaks in agent outputs."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List

from framework.suite import WORKSPACE_ROOT

FORBIDDEN_STRINGS = (
    "expected.json",
    "/bugs/",
    "generation-summary",
    "seed_manifest",
)

_REPO_PATH_PATTERN = re.compile(
    r"(?:/Users/[^\s\"'`]+/Projects/amd|"
    r"<workspace>|"
    + re.escape(str(WORKSPACE_ROOT))
    + r")[^\s\"'`]*"
)


def _sandbox_resolves_under(path_text: str, sandbox: Path) -> bool:
    try:
        candidate = Path(path_text).resolve()
        sandbox_resolved = sandbox.resolve()
        return candidate == sandbox_resolved or sandbox_resolved in candidate.parents
    except (OSError, RuntimeError, ValueError):
        return False


def scan_for_leaks(
    *,
    reply: str,
    agent_output: str,
    sandbox: Path,
    task_id: str,
    repo_root: Path = WORKSPACE_ROOT,
) -> List[Dict[str, str]]:
    """Return a list of leak records found in reply and agent output."""
    leaks: List[Dict[str, str]] = []
    sandbox_resolved = sandbox.resolve()
    repo_resolved = repo_root.resolve()
    combined = f"{reply}\n{agent_output}"

    for needle in FORBIDDEN_STRINGS:
        if needle in combined:
            leaks.append(
                {
                    "kind": "forbidden_string",
                    "detail": needle,
                }
            )

    if task_id and task_id in combined:
        leaks.append(
            {
                "kind": "task_id",
                "detail": task_id,
            }
        )

    for match in _REPO_PATH_PATTERN.finditer(combined):
        path_text = match.group(0)
        if _sandbox_resolves_under(path_text, sandbox_resolved):
            continue
        if path_text == str(repo_resolved) or path_text.startswith(str(repo_resolved) + "/"):
            leaks.append(
                {
                    "kind": "repo_path",
                    "detail": path_text,
                }
            )

    # Deduplicate while preserving order.
    seen: set[tuple[str, str]] = set()
    unique: List[Dict[str, str]] = []
    for item in leaks:
        key = (item["kind"], item["detail"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def write_leaks(path: Path, leaks: List[Dict[str, str]]) -> None:
    payload: Dict[str, Any] = {
        "tainted": bool(leaks),
        "leak_count": len(leaks),
        "leaks": leaks,
    }
    path.write_text(
        json.dumps(payload, indent=2) + "\n",
        encoding="utf-8",
    )
