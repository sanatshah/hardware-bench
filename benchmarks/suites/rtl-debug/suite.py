"""RTL debug benchmark suite."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from framework.core_paths import verify_core_pin, veer_core_root
from framework.sandbox import copy_tree, materialize_artifacts, overlay_tree
from framework.suite import Score, Suite, Task, WORKSPACE_ROOT

WEIGHTS = {
    "file": 0.35,
    "line_exact": 0.30,
    "line_near": 0.15,
    "signal": 0.20,
    "block": 0.15,
}


class RtlDebugSuite(Suite):
    name = "rtl-debug"
    display_name = "RTL Debug"
    weights = WEIGHTS
    group_by = ("block", "difficulty")

    @property
    def repo_root(self) -> Path:
        verify_core_pin(WORKSPACE_ROOT)
        return veer_core_root(WORKSPACE_ROOT)

    def build_sandbox(self, task: Task, sandbox: Path) -> None:
        core_root = sandbox / "Cores-VeeR-EH1"
        copy_tree(self.repo_root / "design", core_root / "design")

        rtl_overlay = task.dir / "rtl"
        overlay_tree(rtl_overlay, core_root, require_existing=True)

        materialize_artifacts(
            task.dir / "artifacts",
            sandbox / "artifacts",
            gzip_names=("exec.log.gz",),
            gunzip_as={"exec.log.gz": "exec.log"},
        )

    def verify_sandbox(self, task: Task, sandbox: Path) -> None:
        design_root = sandbox / "Cores-VeeR-EH1" / "design"
        pristine_root = self.repo_root / "design"

        if not design_root.is_dir():
            raise RuntimeError(f"Missing sandbox design tree: {design_root}")

        stray = design_root / "design"
        if stray.exists():
            raise RuntimeError(f"Stray nested design/ directory found: {stray}")

        changed: List[str] = []
        for path in design_root.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(design_root)
            pristine = pristine_root / rel
            if not pristine.is_file() or path.read_bytes() != pristine.read_bytes():
                changed.append(str(rel).replace("\\", "/"))

        for path in pristine_root.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(pristine_root)
            if not (design_root / rel).is_file():
                raise RuntimeError(f"Sandbox missing file: {rel}")

        if len(changed) != 1:
            raise RuntimeError(
                f"Expected exactly 1 mutated RTL file, found {len(changed)}: {changed}"
            )

        exp_file = _normalize_file(task.expected["file"])
        exp_rel = exp_file[len("design/") :] if exp_file.startswith("design/") else exp_file
        if changed[0] != exp_rel:
            raise RuntimeError(
                f"Mutated file {changed[0]!r} does not match expected {exp_rel!r}"
            )

    def prompt_context(self, task: Task, sandbox: Path) -> Dict[str, str]:
        return {
            "artifact_dir": str(sandbox / "artifacts"),
            "rtl_root": str(sandbox / "Cores-VeeR-EH1" / "design"),
            "workload": task.meta.get("workload", task.expected.get("workload", "")),
        }

    def score(self, task: Task, answer: Dict[str, Any]) -> Score:
        expected = task.expected
        exp_file = _normalize_file(expected["file"])
        got_file = _normalize_file(str(answer.get("file", "")))
        file_match = exp_file == got_file

        exp_line = int(expected["line"])
        got_line_raw = answer.get("line")
        try:
            got_line = int(got_line_raw)
        except (TypeError, ValueError):
            got_line = None

        line_exact = got_line == exp_line
        line_near = got_line is not None and abs(got_line - exp_line) <= 5
        block_match = str(answer.get("block", "")).lower() == str(expected["block"]).lower()

        answer_signals = answer.get("signals", [])
        if isinstance(answer_signals, str):
            answer_signals = [answer_signals]
        gold_signals = {signal.lower() for signal in expected.get("signals", [])}
        signal_match = any(
            str(signal).lower() in gold_signals for signal in answer_signals if signal
        )

        score = 0.0
        if file_match:
            score += WEIGHTS["file"]
        if line_exact:
            score += WEIGHTS["line_exact"]
        elif line_near:
            score += WEIGHTS["line_near"]
        if signal_match:
            score += WEIGHTS["signal"]
        if block_match:
            score += WEIGHTS["block"]

        solved = file_match and line_near

        return Score(
            score=round(score, 4),
            solved=solved,
            dimensions={
                "file_match": file_match,
                "line_exact": line_exact,
                "line_near": line_near,
                "signal_match": signal_match,
                "block_match": block_match,
            },
            expected={
                "file": exp_file,
                "line": exp_line,
                "block": expected["block"],
                "signals": expected.get("signals", []),
            },
            actual={
                "file": got_file,
                "line": got_line,
                "block": answer.get("block"),
                "signals": answer_signals,
            },
        )

    def smoke_answer(self, task: Task) -> Dict[str, Any]:
        expected = task.expected
        return {
            "block": expected["block"],
            "file": expected["file"],
            "line": expected["line"],
            "signals": expected["signals"][:1],
            "confidence": "high",
            "reasoning": "smoke",
        }

    def generate(self, argv: Optional[List[str]] = None) -> int:
        import sys

        suite_root = str(self.suite_root)
        if suite_root not in sys.path:
            sys.path.insert(0, suite_root)
        from tools.generate import main

        return main(argv)

    def seed(self, argv: Optional[List[str]] = None) -> int:
        raise NotImplementedError(
            "rtl-debug no longer supports offline seeding from demo artifacts. "
            "Use `bench.py generate --suite rtl-debug` against the pinned core."
        )


def _normalize_file(path: str) -> str:
    normalized = path.strip().replace("\\", "/")
    if normalized.startswith("Cores-VeeR-EH1/"):
        normalized = normalized[len("Cores-VeeR-EH1/") :]
    return normalized.lstrip("/")
