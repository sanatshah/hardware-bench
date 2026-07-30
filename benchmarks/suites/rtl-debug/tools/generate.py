#!/usr/bin/env python3
"""Generate frozen RTL debug benchmark fixtures from bug specs."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

BENCH_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = BENCH_ROOT.parents[2]
BUGS_DIR = BENCH_ROOT / "bugs"
TASKS_DIR = BENCH_ROOT / "tasks"
GENERATION_LOG = BENCH_ROOT / "generation.log"
GENERATION_DIR = BENCH_ROOT / "generation"
GENERATOR_VERSION = "2.0.0"

sys.path.insert(0, str(BENCH_ROOT))
sys.path.insert(0, str(WORKSPACE_ROOT / "benchmarks"))

from framework.core_paths import core_provenance, verify_core_pin  # noqa: E402
from generation.materialize import materialize_core_checkout  # noqa: E402
from lib.fixture import sanitize_artifact_tree, sanitize_summary_text  # noqa: E402
from lib.inject import (  # noqa: E402
    InjectError,
    apply_mutation,
    load_bug_spec,
    revert_mutation,
    validate_spec_against_tree,
)


def log(message: str) -> None:
    print(message, flush=True)
    with GENERATION_LOG.open("a", encoding="utf-8") as handle:
        handle.write(message + "\n")


def reset_generation_log() -> None:
    GENERATION_LOG.write_text("", encoding="utf-8")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def artifact_checksums(artifacts_dir: Path) -> Dict[str, str]:
    checksums: Dict[str, str] = {}
    for path in sorted(artifacts_dir.iterdir()):
        if path.is_file():
            checksums[path.name] = sha256_file(path)
    return checksums


def list_bug_specs(selected: Optional[List[str]] = None) -> List[Path]:
    specs = sorted(BUGS_DIR.glob("*.json"))
    if not specs:
        raise RuntimeError(f"No bug specs found in {BUGS_DIR}")
    if not selected:
        return specs
    wanted = set(selected)
    by_id = {path.stem: path for path in specs}
    missing = sorted(wanted - set(by_id))
    if missing:
        raise RuntimeError(f"Unknown bug ids: {', '.join(missing)}")
    return [by_id[bug_id] for bug_id in sorted(wanted)]


def run_verification(
    spec: Dict[str, Any],
    run_dir: Path,
    rv_root: Path,
    work_dir: Path,
) -> Dict[str, Any]:
    cmd = [
        str(GENERATION_DIR / "run_verification.sh"),
        spec["workload"],
        "--no-debug",
        "--run-dir",
        str(run_dir),
        "--rv-root",
        str(rv_root),
        "--work-dir",
        str(work_dir),
    ]
    conf_params = spec.get("conf_params", "")
    if conf_params:
        cmd.extend(["--conf-params", conf_params])
    if spec.get("toolchain", False):
        cmd.append("--toolchain")

    completed = subprocess.run(
        cmd,
        cwd=WORKSPACE_ROOT,
        capture_output=True,
        text=True,
    )
    meta_path = run_dir / "metadata.json"
    metadata: Dict[str, Any] = {}
    if meta_path.is_file():
        metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    metadata["command_exit_code"] = completed.returncode
    metadata["stdout_tail"] = completed.stdout[-4000:]
    metadata["stderr_tail"] = completed.stderr[-4000:]
    return metadata


def copy_artifact(name: str, src_dir: Path, dest_dir: Path) -> None:
    src = src_dir / name
    if not src.is_file():
        return
    if name == "exec.log":
        with src.open("rb") as handle:
            with gzip.open(dest_dir / "exec.log.gz", "wb") as gz_handle:
                shutil.copyfileobj(handle, gz_handle)
        return
    if name == "summary.md":
        text = src.read_text(encoding="utf-8")
        (dest_dir / name).write_text(
            sanitize_summary_text(text, workspace_root=WORKSPACE_ROOT),
            encoding="utf-8",
        )
        return
    shutil.copy2(src, dest_dir / name)


def freeze_fixture(
    spec: Dict[str, Any],
    line: int,
    run_dir: Path,
    rv_root: Path,
    provenance: Dict[str, str],
) -> None:
    task_dir = TASKS_DIR / spec["id"]
    artifacts_dir = task_dir / "artifacts"
    rtl_dir = task_dir / "rtl"

    if task_dir.exists():
        shutil.rmtree(task_dir)
    artifacts_dir.mkdir(parents=True)
    rtl_dir.mkdir(parents=True)

    for artifact in ("run.log", "exec.log", "console.log", "metadata.json", "summary.md"):
        copy_artifact(artifact, run_dir, artifacts_dir)

    sanitize_artifact_tree(artifacts_dir, spec, workspace_root=WORKSPACE_ROOT)

    rel_rtl = Path(spec["file"])
    mutated_src = rv_root / rel_rtl
    mutated_dest = rtl_dir / rel_rtl
    mutated_dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(mutated_src, mutated_dest)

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

    checksums = artifact_checksums(artifacts_dir)
    task_meta = {
        "id": spec["id"],
        "workload": spec["workload"],
        "conf_params": spec.get("conf_params", ""),
        "toolchain": bool(spec.get("toolchain", False)),
        "difficulty": spec.get("difficulty", "medium"),
        "block": spec["block"],
        "generator_version": GENERATOR_VERSION,
        "artifact_files": sorted(checksums),
        "artifact_checksums": checksums,
        **provenance,
    }
    (task_dir / "task.json").write_text(
        json.dumps(task_meta, indent=2) + "\n",
        encoding="utf-8",
    )


def generate_one(spec_path: Path, force: bool) -> str:
    spec = load_bug_spec(spec_path)
    task_dir = TASKS_DIR / spec["id"]
    if task_dir.is_dir() and not force:
        log(f"[skip] {spec['id']}: task already exists")
        return "skipped"

    provenance = core_provenance(WORKSPACE_ROOT)

    gen_work = BENCH_ROOT / ".work" / "generation" / spec["id"]
    baseline_run = gen_work / "baseline-run"
    failing_run = gen_work / "failing-run"
    baseline_work = gen_work / "baseline-work"
    failing_work = gen_work / "failing-work"
    baseline_core = gen_work / "baseline-core"
    failing_core = gen_work / "failing-core"

    if gen_work.exists():
        shutil.rmtree(gen_work)
    for path in (
        baseline_run,
        failing_run,
        baseline_work,
        failing_work,
        baseline_core,
        failing_core,
    ):
        path.mkdir(parents=True)

    materialize_core_checkout(baseline_core, workspace=WORKSPACE_ROOT)
    validate_spec_against_tree(baseline_core, spec)

    log(f"[baseline] {spec['id']} running {spec['workload']}")
    baseline_meta = run_verification(spec, baseline_run, baseline_core, baseline_work)
    if baseline_meta.get("result") != "passed":
        raise RuntimeError(
            f"{spec['id']}: baseline workload {spec['workload']} did not pass "
            f"(result={baseline_meta.get('result')})"
        )

    line = 0
    try:
        materialize_core_checkout(failing_core, workspace=WORKSPACE_ROOT)
        line = apply_mutation(failing_core, spec)
        log(f"[inject] {spec['id']} applied at line {line}")

        failing_meta = run_verification(spec, failing_run, failing_core, failing_work)
        if failing_meta.get("result") != "failed":
            log(f"[masked] {spec['id']}: mutation did not fail verification")
            return "masked"

        freeze_fixture(spec, line, failing_run, failing_core, provenance)
        log(f"[freeze] {spec['id']} fixture written to {TASKS_DIR / spec['id']}")
        return "validated"
    finally:
        shutil.rmtree(gen_work, ignore_errors=True)


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bugs", nargs="*", help="Generate only listed bug ids")
    parser.add_argument("--force", action="store_true", help="Regenerate existing tasks")
    parser.add_argument(
        "--require-count",
        type=int,
        default=0,
        help="Exit non-zero unless at least this many tasks validate",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    reset_generation_log()
    verify_core_pin(WORKSPACE_ROOT)
    spec_paths = list_bug_specs(args.bugs)

    results = {"validated": [], "masked": [], "skipped": [], "failed": []}
    for spec_path in spec_paths:
        bug_id = spec_path.stem
        try:
            outcome = generate_one(spec_path, force=args.force)
            results[outcome].append(bug_id)
        except Exception as err:  # noqa: BLE001
            results["failed"].append(bug_id)
            log(f"[failed] {bug_id}: {err}")
            log(traceback.format_exc())

    summary = {
        "validated": results["validated"],
        "masked": results["masked"],
        "skipped": results["skipped"],
        "failed": results["failed"],
        "task_count": len(list(TASKS_DIR.glob("*/expected.json"))),
        **core_provenance(WORKSPACE_ROOT),
        "generator_version": GENERATOR_VERSION,
    }
    (BENCH_ROOT / "generation-summary.json").write_text(
        json.dumps(summary, indent=2) + "\n",
        encoding="utf-8",
    )

    log("")
    log("Generation summary:")
    log(f"  validated: {len(results['validated'])}")
    log(f"  masked:    {len(results['masked'])}")
    log(f"  skipped:   {len(results['skipped'])}")
    log(f"  failed:    {len(results['failed'])}")
    log(f"  tasks:     {summary['task_count']}")

    if args.require_count and summary["task_count"] < args.require_count:
        return 1
    if results["failed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
