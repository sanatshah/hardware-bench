"""Interactive CLI for launching benchmark evaluations."""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence, TypeVar

from framework.grading import (
    format_scores_cli,
    grade_run,
    list_graded_runs,
    load_scores,
    scores_path_for,
    write_grade_outputs,
)
from framework.log import configure_logging
from framework.orchestrator import run_eval
from framework.runners import get_runner, list_runners
from framework.suite import discover_suites, get_suite

T = TypeVar("T")

_USE_COLOR = sys.stdout.isatty()


def _c(code: str, text: str) -> str:
    if not _USE_COLOR:
        return text
    return f"\033[{code}m{text}\033[0m"


def bold(text: str) -> str:
    return _c("1", text)


def dim(text: str) -> str:
    return _c("2", text)


def cyan(text: str) -> str:
    return _c("36", text)


def green(text: str) -> str:
    return _c("32", text)


def yellow(text: str) -> str:
    return _c("33", text)


def magenta(text: str) -> str:
    return _c("35", text)


BANNER = r"""
╔══════════════════════════════════════════════════════════════════════════╗
║                                                                          ║
║   ██████╗██╗   ██╗██████╗ ███████╗ ██████╗ ██████╗          .--.         ║
║  ██╔════╝██║   ██║██╔══██╗██╔════╝██╔═══██╗██╔══██╗        |o_o |        ║
║  ██║     ██║   ██║██████╔╝███████╗██║   ██║██████╔╝        |:_/ |        ║
║  ██║     ██║   ██║██╔══██╗╚════██║██║   ██║██╔══██╗       //   \ \       ║
║  ╚██████╗╚██████╔╝██║  ██║███████║╚██████╔╝██║  ██║      (|     | )      ║
║   ╚═════╝ ╚═════╝ ╚═╝  ╚═╝╚══════╝ ╚═════╝ ╚═╝  ╚═╝     /'\_   _/`\      ║
║   ██████╗ ███████╗███╗   ██╗ ██████╗██╗  ██╗            \___)=(___/      ║
║   ██╔══██╗██╔════╝████╗  ██║██╔════╝██║  ██║                             ║
║   ██████╔╝█████╗  ██╔██╗ ██║██║     ███████║                             ║
║   ██╔══██╗██╔══╝  ██║╚██╗██║██║     ██╔══██║                             ║
║   ██████╔╝███████╗██║ ╚████║╚██████╗██║  ██║                             ║
║   ╚═════╝ ╚══════╝╚═╝  ╚═══╝ ╚═════╝╚═╝  ╚═╝                             ║
║                                                                          ║
║            ★  R T L   E D I T I O N  ★                                   ║
║                                                                          ║
╚══════════════════════════════════════════════════════════════════════════╝
"""


@dataclass
class RunConfig:
    suite: str
    agents: List[str]
    tasks: Optional[List[str]]
    models: dict[str, str] = field(default_factory=dict)
    repeats: int = 1
    concurrency: int = 1
    timeout_sec: int = 900
    grade_after: bool = True
    quiet: bool = False
    verbose: bool = False


def print_banner() -> None:
    print()
    print()
    for line in BANNER.strip("\n").splitlines():
        print(cyan(line))
    print()
    print()
    print(bold("  Welcome to Cursorbench RTL Edition."))
    print(dim("  Answer a few prompts, or press Enter to accept defaults.\n"))


def _prompt(label: str, default: Optional[str] = None) -> str:
    suffix = f" [{dim(default)}]" if default is not None else ""
    try:
        raw = input(f"  {yellow('>')} {label}{suffix}: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\n")
        raise SystemExit(130)
    if not raw and default is not None:
        return default
    return raw


def _prompt_yes_no(label: str, default: bool = True) -> bool:
    hint = "Y/n" if default else "y/N"
    try:
        raw = input(f"  {yellow('>')} {label} ({dim(hint)}): ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print("\n")
        raise SystemExit(130)
    if not raw:
        return default
    return raw in ("y", "yes")


def _prompt_int(label: str, default: int, minimum: int = 1) -> int:
    while True:
        raw = _prompt(label, str(default))
        try:
            value = int(raw)
        except ValueError:
            print(dim(f"    Need an integer >= {minimum}."))
            continue
        if value < minimum:
            print(dim(f"    Need an integer >= {minimum}."))
            continue
        return value


def _pick_one(
    title: str,
    items: Sequence[T],
    label_fn: Callable[[T], str],
    default_index: int = 0,
) -> T:
    print(bold(f"  {title}"))
    for i, item in enumerate(items, start=1):
        marker = green("*") if i - 1 == default_index else dim("o")
        print(f"    {marker} {i}. {label_fn(item)}")
    print()
    default = str(default_index + 1)
    while True:
        raw = _prompt("Choice", default)
        try:
            idx = int(raw)
        except ValueError:
            print(dim("    Enter a number from the list."))
            continue
        if 1 <= idx <= len(items):
            return items[idx - 1]
        print(dim(f"    Pick between 1 and {len(items)}."))


def _pick_many(
    title: str,
    items: Sequence[T],
    label_fn: Callable[[T], str],
    default_indices: Optional[Sequence[int]] = None,
    allow_all: bool = True,
) -> List[T]:
    defaults = set(default_indices or [])
    print(bold(f"  {title}"))
    if allow_all:
        print(dim("    Enter numbers separated by commas, or 'all'."))
    else:
        print(dim("    Enter numbers separated by commas."))
    for i, item in enumerate(items, start=1):
        marker = green("*") if (i - 1) in defaults else dim("o")
        print(f"    {marker} {i}. {label_fn(item)}")
    print()

    if defaults:
        default_str = ",".join(str(i + 1) for i in sorted(defaults))
    elif allow_all:
        default_str = "all"
    else:
        default_str = "1"

    while True:
        raw = _prompt("Choice", default_str).lower()
        if allow_all and raw == "all":
            return list(items)
        parts = [p.strip() for p in raw.replace(" ", ",").split(",") if p.strip()]
        try:
            indices = [int(p) for p in parts]
        except ValueError:
            print(dim("    Use numbers like: 1,3  or  all"))
            continue
        if not indices:
            print(dim("    Pick at least one."))
            continue
        if any(i < 1 or i > len(items) for i in indices):
            print(dim(f"    Each number must be between 1 and {len(items)}."))
            continue
        seen = set()
        chosen: List[T] = []
        for i in indices:
            if i not in seen:
                seen.add(i)
                chosen.append(items[i - 1])
        return chosen


def collect_config() -> RunConfig:
    suites = discover_suites()
    if not suites:
        raise RuntimeError("No suites found under benchmarks/suites/")

    suite_names = sorted(suites)
    default_suite = suite_names.index("rtl-debug") if "rtl-debug" in suite_names else 0
    suite_name = _pick_one(
        "Select a suite",
        suite_names,
        label_fn=lambda n: f"{n}  {dim(f'- {suites[n].display_name}')}",
        default_index=default_suite,
    )
    print()

    runners = list_runners()
    if not runners:
        raise RuntimeError("No agent runners registered.")
    default_agents = [i for i, r in enumerate(runners) if r.name == "cursor"] or [0]
    selected_runners = _pick_many(
        "Select agent(s)",
        runners,
        label_fn=lambda r: (
            f"{r.name}  {dim(f'- {r.display_name} (default: {r.default_model})')}"
        ),
        default_indices=default_agents,
        allow_all=True,
    )
    agent_names = [r.name for r in selected_runners]
    print()

    suite = get_suite(suite_name)
    all_tasks = suite.list_tasks()
    task_mode = _pick_one(
        f"Tasks  {dim(f'({len(all_tasks)} available)')}",
        ["all", "pick"],
        label_fn=lambda m: "Run all tasks" if m == "all" else "Pick specific tasks",
        default_index=0,
    )
    print()

    selected_tasks: Optional[List[str]] = None
    if task_mode == "pick":
        chosen = _pick_many(
            "Select task(s)",
            all_tasks,
            label_fn=lambda t: t.id,
            allow_all=True,
        )
        selected_tasks = [t.id for t in chosen]
        print()

    models: dict[str, str] = {}
    if _prompt_yes_no("Override model(s)?", default=False):
        for runner in selected_runners:
            model = _prompt(f"Model for {runner.name}", runner.default_model)
            if model != runner.default_model:
                models[runner.name] = model
        print()

    advanced = _prompt_yes_no("Configure repeats / concurrency / timeout?", default=False)
    repeats, concurrency, timeout_sec = 1, 1, 900
    if advanced:
        repeats = _prompt_int("Repeats", 1)
        concurrency = _prompt_int("Concurrency", 1)
        timeout_sec = _prompt_int("Timeout seconds", 900, minimum=60)
        print()

    grade_after = _prompt_yes_no("Auto-grade when the run finishes?", default=True)
    print()

    return RunConfig(
        suite=suite_name,
        agents=agent_names,
        tasks=selected_tasks,
        models=models,
        repeats=repeats,
        concurrency=concurrency,
        timeout_sec=timeout_sec,
        grade_after=grade_after,
    )


def print_summary(cfg: RunConfig) -> None:
    suite = get_suite(cfg.suite)
    task_count = len(suite.list_tasks(cfg.tasks))
    print(bold("  -- Run plan --------------------------------"))
    print(f"    Suite        {cyan(cfg.suite)}")
    print(f"    Agents       {cyan(', '.join(cfg.agents))}")
    filtered = " (filtered)" if cfg.tasks else " (all)"
    print(f"    Tasks        {cyan(str(task_count))}{dim(filtered)}")
    if cfg.models:
        model_str = ", ".join(f"{a}={m}" for a, m in sorted(cfg.models.items()))
        print(f"    Models       {cyan(model_str)}")
    else:
        defaults = [
            f"{name}={get_runner(name).default_model}" for name in cfg.agents
        ]
        print(f"    Models       {dim(', '.join(defaults))}")
    print(f"    Repeats      {cyan(str(cfg.repeats))}")
    print(f"    Concurrency  {cyan(str(cfg.concurrency))}")
    print(f"    Timeout      {cyan(str(cfg.timeout_sec))}s")
    print(f"    Auto-grade   {cyan('yes' if cfg.grade_after else 'no')}")
    print(bold("  --------------------------------------------"))
    print()


def execute_config(cfg: RunConfig) -> int:
    configure_logging(quiet=cfg.quiet, verbose=cfg.verbose)
    suite = get_suite(cfg.suite)
    tasks = suite.list_tasks(cfg.tasks)

    agents = []
    for agent_name in cfg.agents:
        runner = get_runner(agent_name)
        model = cfg.models.get(agent_name, runner.default_model)
        agents.append((runner, model))

    print(magenta("\n  > Launching evaluation...\n"))
    run_root = run_eval(
        suite=suite,
        suite_name=cfg.suite,
        tasks=tasks,
        agents=agents,
        repeats=max(1, cfg.repeats),
        concurrency=max(1, cfg.concurrency),
        timeout_sec=max(60, cfg.timeout_sec),
        run_id=None,
    )
    print(green(f"\n  Run complete: {run_root}"))

    if cfg.grade_after:
        print(magenta("\n  > Grading...\n"))
        scores = grade_run(suite, cfg.suite, run_root.name)
        scores_path, report_path = write_grade_outputs(
            suite, cfg.suite, run_root.name, scores
        )
        summary = scores["summary"]["agents"]
        print(bold("  -- Results ---------------------------------"))
        for agent, stats in sorted(summary.items()):
            rate = stats["solve_rate"] * 100
            line = (
                f"    {agent}: {stats['solved']}/{stats['attempts']} solved "
                f"({rate:.1f}%), mean {stats['mean_score']:.3f}"
            )
            print(green(line) if stats["solved"] == stats["attempts"] else yellow(line))
        print(bold("  --------------------------------------------"))
        print(f"\n  Scores: {scores_path}")
        print(f"  Report: {report_path}")
    else:
        print(
            dim(
                f"\n  Grade later with:\n"
                f"    python3 benchmarks/bench.py grade "
                f"--suite {cfg.suite} --run-id {run_root.name}"
            )
        )

    print()
    return 0


def interactive_run() -> int:
    try:
        cfg = collect_config()
    except RuntimeError as exc:
        print(f"\n  Error: {exc}\n", file=sys.stderr)
        return 1

    print_summary(cfg)
    if not _prompt_yes_no("Start this run?", default=True):
        print(dim("\n  Aborted.\n"))
        return 0

    return execute_config(cfg)


def interactive_scores() -> int:
    runs = list_graded_runs()
    if not runs:
        print(dim("\n  No graded runs found."))
        print(
            dim(
                "  Grade a run first, or launch a benchmark with auto-grade enabled.\n"
            )
        )
        return 1

    # Newest first already; keep a reasonable menu size
    display = runs[:30]
    chosen = _pick_one(
        f"Select a graded run  {dim(f'({len(runs)} total, showing {len(display)})')}",
        display,
        label_fn=lambda r: f"{r['suite']} / {r['run_id']}",
        default_index=0,
    )
    print()

    detailed = _prompt_yes_no("Show per-task details?", default=False)
    print()

    try:
        scores = load_scores(chosen["suite"], chosen["run_id"])
    except RuntimeError as exc:
        print(f"\n  Error: {exc}\n", file=sys.stderr)
        return 1

    print(bold("  -- Scores ----------------------------------"))
    # Indent formatted output slightly for consistency
    body = format_scores_cli(scores, detailed=detailed).rstrip("\n")
    for line in body.splitlines():
        print(f"  {line}" if line else "")
    print(bold("  --------------------------------------------"))
    print(f"\n  File: {scores_path_for(chosen['suite'], chosen['run_id'])}\n")
    return 0


def cmd_interactive(_args: argparse.Namespace) -> int:
    print_banner()
    action = _pick_one(
        "What would you like to do?",
        ["run", "scores", "quit"],
        label_fn=lambda a: {
            "run": "Run a benchmark",
            "scores": "View scores from a previous run",
            "quit": "Quit",
        }[a],
        default_index=0,
    )
    print()

    if action == "quit":
        print(dim("  Bye.\n"))
        return 0
    if action == "scores":
        return interactive_scores()
    return interactive_run()
