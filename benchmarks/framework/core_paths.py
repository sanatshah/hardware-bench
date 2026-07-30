"""Pinned upstream VeeR EH1 source resolution and verification."""

from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

BENCHMARKS_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = BENCHMARKS_ROOT.parent
PIN_MANIFEST = WORKSPACE_ROOT / "veer-core.pin.json"
DEFAULT_CORE_REL = "Cores-VeeR-EH1"


@dataclass(frozen=True)
class CorePin:
    repo: str
    ref: str
    path: str = DEFAULT_CORE_REL

    @property
    def short_ref(self) -> str:
        return self.ref[:12]


def load_pin(manifest: Optional[Path] = None) -> CorePin:
    path = manifest or PIN_MANIFEST
    if not path.is_file():
        raise RuntimeError(f"Missing core pin manifest: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    return CorePin(
        repo=data["repo"],
        ref=data["ref"],
        path=data.get("path", DEFAULT_CORE_REL),
    )


def veer_core_root(workspace: Optional[Path] = None) -> Path:
    override = os.environ.get("VEER_CORE_ROOT")
    if override:
        return Path(override).resolve()
    root = workspace or WORKSPACE_ROOT
    return (root / DEFAULT_CORE_REL).resolve()


def _git(args: list[str], *, cwd: Path) -> str:
    completed = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or completed.stdout.strip())
    return completed.stdout.strip()


def verify_core_pin(
    workspace: Optional[Path] = None,
    *,
    require_clean: bool = False,
) -> CorePin:
    """Ensure the submodule exists and matches the pinned upstream commit."""
    pin = load_pin()
    core_root = veer_core_root(workspace)

    if not core_root.is_dir():
        raise RuntimeError(
            f"VeeR core not found at {core_root}. Run: git submodule update --init {pin.path}"
        )

    head = _git(["rev-parse", "HEAD"], cwd=core_root)
    if head != pin.ref:
        raise RuntimeError(
            f"VeeR core at {head[:12]} does not match pin {pin.ref[:12]}. "
            f"Run: git submodule update --init {pin.path}"
        )

    if require_clean:
        status = _git(["status", "--porcelain"], cwd=core_root)
        if status:
            raise RuntimeError(f"VeeR core submodule has local modifications:\n{status}")

    return pin


def core_provenance(workspace: Optional[Path] = None) -> dict[str, str]:
    pin = verify_core_pin(workspace)
    return {
        "core_repo": pin.repo,
        "core_ref": pin.ref,
        "core_path": pin.path,
    }
