#!/usr/bin/env python3
"""Unified benchmark evaluation CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

BENCHMARKS_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCHMARKS_ROOT))

from framework.grading import (  # noqa: E402
    format_scores_cli,
    grade_run,
    grade_smoke,
    list_graded_runs,
    load_scores,
    scores_path_for,
    write_grade_outputs,
)
from framework.interactive import cmd_interactive  # noqa: E402
from framework.log import configure_logging, get_logger  # noqa: E402
from framework.orchestrator import run_eval  # noqa: E402
from framework.runners import AGENT_RUNNERS, get_runner, list_runners  # noqa: E402
from framework.suite import discover_suites, get_suite  # noqa: E402

log = get_logger(__name__)


def parse_model_overrides(values: Optional[List[str]]) -> Dict[str, str]:
    overrides: Dict[str, str] = {}
    if not values:
        return overrides
    for item in values:
        if "=" not in item:
            raise argparse.ArgumentTypeError(
                f"Invalid --model value {item!r}; expected agent=model"
            )
        agent, model = item.split("=", 1)
        overrides[agent.strip()] = model.strip()
    return overrides


def cmd_list(_args: argparse.Namespace) -> int:
    suites = discover_suites()
    runners = list_runners()
    print("Suites:")
    for name in sorted(suites):
        suite = suites[name]
        try:
            task_count = len(suite.list_tasks())
        except RuntimeError:
            task_count = 0
        print(f"  {name:20} {suite.display_name} ({task_count} tasks)")
    print("\nAgents:")
    for runner in runners:
        print(f"  {runner.name:20} {runner.display_name} (default model: {runner.default_model})")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    configure_logging(quiet=args.quiet, verbose=args.verbose)
    suite = get_suite(args.suite)
    tasks = suite.list_tasks(args.tasks)
    model_overrides = parse_model_overrides(args.model)

    agents = []
    for agent_name in args.agent:
        runner = get_runner(agent_name)
        model = model_overrides.get(agent_name, runner.default_model)
        agents.append((runner, model))

    run_root = run_eval(
        suite=suite,
        suite_name=args.suite,
        tasks=tasks,
        agents=agents,
        repeats=max(1, args.repeats),
        concurrency=max(1, args.concurrency),
        timeout_sec=max(60, args.timeout_sec),
        run_id=args.run_id,
    )
    print(f"Run complete: {run_root}")
    print(f"Grade with: python3 benchmarks/bench.py grade --suite {args.suite} --run-id {run_root.name}")
    return 0


def cmd_grade(args: argparse.Namespace) -> int:
    configure_logging(quiet=args.quiet, verbose=args.verbose)
    suite = get_suite(args.suite)
    log.info("Grading run %s/%s", args.suite, args.run_id)
    scores = grade_run(suite, args.suite, args.run_id)
    scores_path, report_path = write_grade_outputs(suite, args.suite, args.run_id, scores)
    summary = scores["summary"]["agents"]
    for agent, stats in sorted(summary.items()):
        log.info(
            "%s: %d/%d solved (%.1f%%), mean score %.3f",
            agent,
            stats["solved"],
            stats["attempts"],
            stats["solve_rate"] * 100,
            stats["mean_score"],
        )
    print(f"Wrote {scores_path}")
    print(f"Wrote {report_path}")
    return 0


def cmd_scores(args: argparse.Namespace) -> int:
    if args.list or not args.run_id:
        runs = list_graded_runs(args.suite)
        if not runs:
            scope = f" for suite {args.suite}" if args.suite else ""
            print(f"No graded runs found{scope}.")
            print("Grade a run first with: python3 benchmarks/bench.py grade --suite <suite> --run-id <id>")
            return 1
        print("Graded runs (newest first):")
        for row in runs:
            print(f"  {row['suite']:20} {row['run_id']}")
        if not args.run_id:
            print("\nView one with: python3 benchmarks/bench.py scores --suite <suite> --run-id <id>")
            return 0

    if not args.suite:
        print("error: --suite is required with --run-id", file=sys.stderr)
        return 2

    try:
        scores = load_scores(args.suite, args.run_id)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    path = scores_path_for(args.suite, args.run_id)
    if args.raw:
        print(json.dumps(scores, indent=2))
        return 0

    print(format_scores_cli(scores, detailed=args.detailed), end="")
    print(f"File: {path}")
    return 0


def cmd_smoke(args: argparse.Namespace) -> int:
    suite = get_suite(args.suite)
    scores = {"run_id": "smoke", "suite": args.suite, **grade_smoke(suite)}
    out = BENCHMARKS_ROOT / "runs" / args.suite / "smoke-scores.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scores, indent=2) + "\n", encoding="utf-8")
    solved = scores["summary"]["agents"].get("smoke", {}).get("solved", 0)
    total = scores["summary"]["agents"].get("smoke", {}).get("attempts", 0)
    print(f"Smoke grade: {solved}/{total} solved")
    print(f"Wrote {out}")
    return 0 if solved == total else 1


def cmd_generate(args: argparse.Namespace) -> int:
    suite = get_suite(args.suite)
    passthrough = args.passthrough or []
    return suite.generate(passthrough)


def cmd_seed(args: argparse.Namespace) -> int:
    suite = get_suite(args.suite)
    passthrough = args.passthrough or []
    return suite.seed(passthrough)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=False)

    interactive_parser = sub.add_parser(
        "interactive",
        aliases=["i"],
        help="Interactive launcher (default when no command is given)",
    )
    interactive_parser.set_defaults(func=cmd_interactive)

    list_parser = sub.add_parser("list", help="List suites and agents")
    list_parser.set_defaults(func=cmd_list)

    run_parser = sub.add_parser("run", help="Run benchmark eval")
    run_parser.add_argument("--suite", required=True)
    run_parser.add_argument(
        "--agent",
        action="append",
        dest="agents",
        help="Agent to run (repeatable; default: cursor)",
    )
    run_parser.add_argument("--tasks", nargs="*", help="Task ids (default: all)")
    run_parser.add_argument(
        "--model",
        action="append",
        help="Per-agent model override as agent=model (repeatable)",
    )
    run_parser.add_argument("--repeats", type=int, default=1)
    run_parser.add_argument("--concurrency", type=int, default=1)
    run_parser.add_argument("--timeout-sec", type=int, default=900)
    run_parser.add_argument("--run-id", help="Optional run id")
    run_parser.add_argument("-q", "--quiet", action="store_true", help="Suppress progress logs")
    run_parser.add_argument("-v", "--verbose", action="store_true", help="Verbose debug logs")
    run_parser.set_defaults(func=cmd_run, agent=None, quiet=False, verbose=False)

    grade_parser = sub.add_parser("grade", help="Grade a completed run")
    grade_parser.add_argument("--suite", required=True)
    grade_parser.add_argument("--run-id", required=True)
    grade_parser.add_argument("-q", "--quiet", action="store_true")
    grade_parser.add_argument("-v", "--verbose", action="store_true")
    grade_parser.set_defaults(func=cmd_grade, quiet=False, verbose=False)

    scores_parser = sub.add_parser(
        "scores",
        help="View scores.json for a graded run",
    )
    scores_parser.add_argument("--suite", help="Suite name (required with --run-id)")
    scores_parser.add_argument("--run-id", help="Run id to display")
    scores_parser.add_argument(
        "--list",
        action="store_true",
        help="List graded runs (default when --run-id is omitted)",
    )
    scores_parser.add_argument(
        "--raw",
        action="store_true",
        help="Print raw scores.json",
    )
    scores_parser.add_argument(
        "-d",
        "--detailed",
        action="store_true",
        help="Include per-task table",
    )
    scores_parser.set_defaults(func=cmd_scores)

    smoke_parser = sub.add_parser("smoke", help="Grade perfect answers without agents")
    smoke_parser.add_argument("--suite", required=True)
    smoke_parser.set_defaults(func=cmd_smoke)

    gen_parser = sub.add_parser("generate", help="Generate suite fixtures")
    gen_parser.add_argument("--suite", required=True)
    gen_parser.add_argument("passthrough", nargs=argparse.REMAINDER)
    gen_parser.set_defaults(func=cmd_generate)

    seed_parser = sub.add_parser("seed", help="Seed suite fixtures offline")
    seed_parser.add_argument("--suite", required=True)
    seed_parser.add_argument("passthrough", nargs=argparse.REMAINDER)
    seed_parser.set_defaults(func=cmd_seed)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        return cmd_interactive(args)

    if args.command == "run":
        args.agent = args.agents or ["cursor"]

    if args.command in ("generate", "seed") and args.passthrough[:1] == ["--"]:
        args.passthrough = args.passthrough[1:]

    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
