#!/usr/bin/env python3
"""Integrity tests for the benchmark repository."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BENCHMARKS_ROOT = REPO_ROOT / "benchmarks"
sys.path.insert(0, str(BENCHMARKS_ROOT))

from framework.core_paths import load_pin, verify_core_pin  # noqa: E402
from framework.suite import get_suite  # noqa: E402


class BenchmarkIntegrityTests(unittest.TestCase):
    def test_pin_manifest_matches_submodule(self) -> None:
        pin = load_pin()
        self.assertEqual(
            pin.ref,
            "d04b1c7ae675a63dc4307cacfd10547ec937b928",
        )
        verified = verify_core_pin(REPO_ROOT)
        self.assertEqual(verified.ref, pin.ref)

    def test_rtl_debug_tasks_have_provenance(self) -> None:
        tasks_dir = BENCHMARKS_ROOT / "suites" / "rtl-debug" / "tasks"
        for task_dir in sorted(tasks_dir.iterdir()):
            expected = task_dir / "expected.json"
            task_json = task_dir / "task.json"
            if not expected.is_file():
                continue
            self.assertTrue(task_json.is_file(), f"missing task.json for {task_dir.name}")
            meta = json.loads(task_json.read_text(encoding="utf-8"))
            for key in ("core_ref", "core_repo", "generator_version", "artifact_checksums"):
                self.assertIn(key, meta, f"{task_dir.name} missing {key}")

    def test_bug_specs_validate_against_pin(self) -> None:
        sys.path.insert(0, str(BENCHMARKS_ROOT / "suites" / "rtl-debug"))
        from lib.inject import load_bug_spec, validate_spec_against_tree  # noqa: E402

        core = REPO_ROOT / "Cores-VeeR-EH1"
        for spec_path in sorted((BENCHMARKS_ROOT / "suites" / "rtl-debug" / "bugs").glob("*.json")):
            spec = load_bug_spec(spec_path)
            validate_spec_against_tree(core, spec)

    def test_sandbox_builds_for_first_task(self) -> None:
        suite = get_suite("rtl-debug")
        tasks = suite.list_tasks(["dec-ib-i0-wen-polarity"])
        sandbox = REPO_ROOT / "benchmarks" / ".work" / "test-sandbox"
        if sandbox.exists():
            import shutil

            shutil.rmtree(sandbox)
        sandbox.mkdir(parents=True)
        suite.build_sandbox(tasks[0], sandbox)
        suite.verify_sandbox(tasks[0], sandbox)
        self.assertTrue((sandbox / "Cores-VeeR-EH1" / "design").is_dir())
        self.assertTrue((sandbox / "artifacts" / "exec.log").is_file())


if __name__ == "__main__":
    unittest.main()
