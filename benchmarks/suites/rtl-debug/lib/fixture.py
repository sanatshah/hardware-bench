#!/usr/bin/env python3
"""Freeze benchmark task fixtures from bug specs and artifact sources."""

from __future__ import annotations

import gzip
import json
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

from lib.inject import apply_mutation, load_bug_spec, read_text, validate_spec_against_tree

_HOST_PATH_PATTERN = re.compile(r"/Users/[^\s\"'`]+/Projects/amd")
_DOCKER_WORKSPACE_PATTERN = re.compile(r"/workspace(?:/[^\s\"'`]+)?")


def sanitize_summary_text(text: str, workspace_root: Optional[Path] = None) -> str:
    """Remove host-specific absolute paths from artifact summaries."""
    if workspace_root is not None:
        text = text.replace(str(workspace_root), "<workspace>")
    text = _DOCKER_WORKSPACE_PATTERN.sub("<workspace>", text)
    return _HOST_PATH_PATTERN.sub("<workspace>", text)


def sanitize_log_text(text: str, *, bug_id: Optional[str] = None, workspace_root: Optional[Path] = None) -> str:
    text = sanitize_summary_text(text, workspace_root=workspace_root)
    if bug_id:
        text = text.replace(bug_id, "<task>")
        text = text.replace(f"{bug_id}/failing-work", "<task-work>")
        text = text.replace(f"{bug_id}/baseline-work", "<task-work>")
        text = text.replace(f"{bug_id}/failing-run", "<task-run>")
        text = text.replace(f"{bug_id}/baseline-run", "<task-run>")
    return text


def sanitize_metadata(metadata: Dict[str, Any], spec: Dict[str, Any]) -> Dict[str, Any]:
    cleaned = dict(metadata)
    for key in ("rv_root", "work_dir", "run_dir", "artifact_dir"):
        cleaned.pop(key, None)
    cleaned["test"] = spec["workload"]
    cleaned["result"] = "failed"
    return cleaned


def sanitize_artifact_tree(dest_dir: Path, spec: Dict[str, Any], workspace_root: Optional[Path] = None) -> None:
    bug_id = spec["id"]
    summary = dest_dir / "summary.md"
    if summary.is_file():
        summary.write_text(
            sanitize_log_text(summary.read_text(encoding="utf-8"), bug_id=bug_id, workspace_root=workspace_root),
            encoding="utf-8",
        )
    for name in ("run.log", "console.log"):
        path = dest_dir / name
        if path.is_file():
            path.write_text(
                sanitize_log_text(path.read_text(encoding="utf-8"), bug_id=bug_id, workspace_root=workspace_root),
                encoding="utf-8",
            )
    meta_path = dest_dir / "metadata.json"
    if meta_path.is_file():
        metadata = json.loads(meta_path.read_text(encoding="utf-8"))
        (dest_dir / "metadata.json").write_text(
            json.dumps(sanitize_metadata(metadata, spec), indent=2) + "\n",
            encoding="utf-8",
        )


def sanitize_summary_file(path: Path, workspace_root: Optional[Path] = None) -> None:
    if not path.is_file():
        return
    original = path.read_text(encoding="utf-8")
    cleaned = sanitize_summary_text(original, workspace_root=workspace_root)
    if cleaned != original:
        path.write_text(cleaned, encoding="utf-8")


def build_mutated_overlay(repo_root: Path, spec: Dict[str, Any], dest_rtl: Path) -> int:
    """Apply mutation to a copy of one RTL file; return gold line number."""
    src = repo_root / spec["file"]
    dest_rtl.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest_rtl)

    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp) / "Cores-VeeR-EH1"
        scratch.mkdir(parents=True)
        rel_parent = Path(spec["file"]).parent
        (scratch / rel_parent).mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, scratch / spec["file"])
        line = apply_mutation(scratch, spec)
        shutil.copy2(scratch / spec["file"], dest_rtl)
    return line


def write_exec_log_gz(src: Path, dest_gz: Path, jira_payload: Optional[Path] = None) -> None:
    if src.is_file():
        with src.open("rb") as handle:
            with gzip.open(dest_gz, "wb") as gz_handle:
                shutil.copyfileobj(handle, gz_handle)
        return
    if jira_payload and jira_payload.is_file():
        payload = json.loads(jira_payload.read_text(encoding="utf-8"))
        tail = payload.get("execLogTail", "")
        if isinstance(tail, str) and tail.strip():
            body = tail.replace("\\n", "\n")
            if not body.startswith("//"):
                body = "// exec.log (tail from archived jira payload)\n" + body
            with gzip.open(dest_gz, "wt", encoding="utf-8") as handle:
                handle.write(body)
            return
    body = "// exec.log placeholder\n"
    with gzip.open(dest_gz, "wt", encoding="utf-8") as handle:
        handle.write(body)


def copy_artifact_tree(src_dir: Path, dest_dir: Path, spec: Dict[str, Any]) -> None:
    dest_dir.mkdir(parents=True, exist_ok=True)
    workspace_root = src_dir
    while workspace_root.name and workspace_root.name != "amd":
        workspace_root = workspace_root.parent
    if workspace_root.name != "amd":
        workspace_root = None

    for name in ("run.log", "console.log"):
        src = src_dir / name
        if src.is_file():
            shutil.copy2(src, dest_dir / name)

    summary_src = src_dir / "summary.md"
    if summary_src.is_file():
        summary_text = sanitize_summary_text(
            summary_src.read_text(encoding="utf-8"),
            workspace_root=workspace_root,
        )
        (dest_dir / "summary.md").write_text(summary_text, encoding="utf-8")

    exec_src = src_dir / "exec.log"
    jira_payload = src_dir / "jira-automation-payload.json"
    write_exec_log_gz(exec_src, dest_dir / "exec.log.gz", jira_payload=jira_payload)

    meta_src = src_dir / "metadata.json"
    if meta_src.is_file():
        metadata = json.loads(meta_src.read_text(encoding="utf-8"))
    else:
        metadata = {}
    metadata.update(
        {
            "test": spec["workload"],
            "result": "failed",
            "target": metadata.get("target", "default"),
            "snapshot": metadata.get("snapshot", "default"),
            "conf_params": spec.get("conf_params", metadata.get("conf_params", "")),
            "used_toolchain": bool(spec.get("toolchain", metadata.get("used_toolchain", False))),
            "debug": metadata.get("debug", False),
        }
    )
    (dest_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n",
        encoding="utf-8",
    )


def freeze_task(
    repo_root: Path,
    tasks_dir: Path,
    spec: Dict[str, Any],
    line: int,
    artifact_src: Path,
    source: str,
) -> Path:
    task_dir = tasks_dir / spec["id"]
    if task_dir.exists():
        shutil.rmtree(task_dir)

    artifacts_dir = task_dir / "artifacts"
    rtl_dir = task_dir / "rtl"
    rtl_dest = rtl_dir / spec["file"]
    build_mutated_overlay(repo_root, spec, rtl_dest)
    copy_artifact_tree(artifact_src, artifacts_dir, spec)
    sanitize_artifact_tree(artifacts_dir, spec, workspace_root=repo_root.parent)

    expected = {
        "id": spec["id"],
        "block": spec["block"],
        "file": spec["file"],
        "line": line,
        "signals": spec["gold"]["signals"],
        "workload": spec["workload"],
        "difficulty": spec.get("difficulty", "medium"),
        "note": spec.get("gold", {}).get("note", ""),
    }
    (task_dir / "expected.json").write_text(
        json.dumps(expected, indent=2) + "\n",
        encoding="utf-8",
    )

    task_meta = {
        "id": spec["id"],
        "workload": spec["workload"],
        "conf_params": spec.get("conf_params", ""),
        "toolchain": bool(spec.get("toolchain", False)),
        "difficulty": spec.get("difficulty", "medium"),
        "block": spec["block"],
        "artifact_source": str(artifact_src),
        "fixture_source": source,
        "artifact_files": sorted(
            path.name for path in artifacts_dir.iterdir() if path.is_file()
        ),
    }
    (task_dir / "task.json").write_text(
        json.dumps(task_meta, indent=2) + "\n",
        encoding="utf-8",
    )
    return task_dir


def gold_line_for_spec(repo_root: Path, spec: Dict[str, Any]) -> int:
    validate_spec_against_tree(repo_root, spec)
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp) / "Cores-VeeR-EH1"
        scratch.mkdir(parents=True)
        rel_parent = Path(spec["file"]).parent
        (scratch / rel_parent).mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo_root / spec["file"], scratch / spec["file"])
        return apply_mutation(scratch, spec)
