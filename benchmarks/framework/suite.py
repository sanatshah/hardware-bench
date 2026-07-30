"""Suite contract, task loading, and discovery."""

from __future__ import annotations

import importlib.util
import json
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Type

from framework.answers import extract_json_fence
from framework.prompts import load_template, render_template

BENCHMARKS_ROOT = Path(__file__).resolve().parents[1]
SUITES_DIR = BENCHMARKS_ROOT / "suites"
WORKSPACE_ROOT = BENCHMARKS_ROOT.parent


@dataclass
class Task:
    id: str
    dir: Path
    meta: Dict[str, Any]
    expected: Dict[str, Any]


@dataclass
class Score:
    score: float
    solved: bool
    dimensions: Dict[str, bool] = field(default_factory=dict)
    expected: Dict[str, Any] = field(default_factory=dict)
    actual: Dict[str, Any] = field(default_factory=dict)


class Suite(ABC):
    name: str = ""
    display_name: str = ""
    weights: Dict[str, float] = {}
    group_by: tuple[str, ...] = ()

    def __init__(self, suite_root: Path) -> None:
        self.suite_root = suite_root

    @property
    def prompt_template_path(self) -> Path:
        return self.suite_root / "prompt_template.md"

    def tasks_dir(self) -> Path:
        return self.suite_root / "tasks"

    def list_tasks(self, selected: Optional[List[str]] = None) -> List[Task]:
        tasks_dir = self.tasks_dir()
        paths = sorted(
            path for path in tasks_dir.iterdir() if (path / "expected.json").is_file()
        )
        if not paths:
            raise RuntimeError(f"No tasks found under {tasks_dir}")
        if not selected:
            return [self._load_task(path) for path in paths]
        wanted = set(selected)
        by_id = {path.name: path for path in paths}
        missing = sorted(wanted - set(by_id))
        if missing:
            raise RuntimeError(f"Unknown task ids: {', '.join(missing)}")
        return [self._load_task(by_id[task_id]) for task_id in sorted(wanted)]

    def _load_task(self, task_dir: Path) -> Task:
        meta_path = task_dir / "task.json"
        expected_path = task_dir / "expected.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
        expected = json.loads(expected_path.read_text(encoding="utf-8"))
        return Task(id=task_dir.name, dir=task_dir, meta=meta, expected=expected)

    @abstractmethod
    def build_sandbox(self, task: Task, sandbox: Path) -> None:
        """Populate sandbox directory with task-specific inputs."""

    def verify_sandbox(self, task: Task, sandbox: Path) -> None:
        """Validate sandbox integrity after build_sandbox (default: no-op)."""

    def prompt_context(self, task: Task, sandbox: Path) -> Dict[str, str]:
        return {}

    def render_prompt(self, task: Task, sandbox: Path) -> str:
        template = load_template(self.prompt_template_path)
        return render_template(template, **self.prompt_context(task, sandbox))

    def parse_answer(self, reply: str) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
        return extract_json_fence(reply)

    @abstractmethod
    def score(self, task: Task, answer: Dict[str, Any]) -> Score:
        """Score a parsed answer against task gold labels."""

    def smoke_answer(self, task: Task) -> Dict[str, Any]:
        raise NotImplementedError(f"Suite {self.name} does not define smoke_answer()")

    def generate(self, argv: Optional[List[str]] = None) -> int:
        raise NotImplementedError(f"Suite {self.name} does not support generate")

    def seed(self, argv: Optional[List[str]] = None) -> int:
        raise NotImplementedError(f"Suite {self.name} does not support seed")


def _load_suite_module(path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(f"bench_suite_{path.parent.name}", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load suite module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _find_suite_class(module: Any) -> Type[Suite]:
    candidates: List[Type[Suite]] = []
    for value in vars(module).values():
        if (
            isinstance(value, type)
            and issubclass(value, Suite)
            and value is not Suite
            and getattr(value, "name", "")
        ):
            candidates.append(value)
    if not candidates:
        raise RuntimeError(f"No Suite subclass found in {module.__file__}")
    if len(candidates) > 1:
        names = ", ".join(cls.__name__ for cls in candidates)
        raise RuntimeError(f"Multiple Suite subclasses in {module.__file__}: {names}")
    return candidates[0]


def discover_suites() -> Dict[str, Suite]:
    suites: Dict[str, Suite] = {}
    if not SUITES_DIR.is_dir():
        return suites
    for suite_py in sorted(SUITES_DIR.glob("*/suite.py")):
        module = _load_suite_module(suite_py)
        suite_cls = _find_suite_class(module)
        instance = suite_cls(suite_py.parent)
        suites[instance.name] = instance
    return suites


def get_suite(name: str) -> Suite:
    suites = discover_suites()
    if name not in suites:
        available = ", ".join(sorted(suites)) or "(none)"
        raise RuntimeError(f"Unknown suite {name!r}. Available: {available}")
    return suites[name]
