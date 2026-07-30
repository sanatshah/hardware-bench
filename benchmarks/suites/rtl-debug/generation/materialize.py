"""Materialize disposable VeeR core checkouts for fixture generation."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

BENCH_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = BENCH_ROOT.parents[2]
WORKLOADS_DIR = BENCH_ROOT / "workloads"

sys.path.insert(0, str(WORKSPACE_ROOT / "benchmarks"))
from framework.core_paths import verify_core_pin, veer_core_root  # noqa: E402
from framework.sandbox import copy_tree, overlay_tree  # noqa: E402


def materialize_core_checkout(
    dest: Path,
    *,
    workspace: Path | None = None,
) -> Path:
    """Copy the pinned submodule and apply the benchmark workload overlay."""
    root = workspace or WORKSPACE_ROOT
    verify_core_pin(root)
    core_root = veer_core_root(root)

    if dest.exists():
        shutil.rmtree(dest)
    copy_tree(core_root, dest)
    overlay_tree(WORKLOADS_DIR, dest)
    return dest


def apply_workload_overlay(checkout: Path) -> None:
    overlay_tree(WORKLOADS_DIR, checkout)
