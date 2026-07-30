"""Grade benchmark runs and render reports."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from framework.orchestrator import run_dir_for
from framework.suite import Score, Suite, Task

BENCHMARKS_ROOT = Path(__file__).resolve().parents[1]


def load_reply(path: Path) -> str:
    if path.is_file():
        return path.read_text(encoding="utf-8")
    answer_json = path.parent / "answer.json"
    if answer_json.is_file():
        payload = json.loads(answer_json.read_text(encoding="utf-8"))
        raw = payload.get("raw_reply")
        if isinstance(raw, str):
            return raw
    return ""


def load_leaks(attempt_dir: Path) -> List[Dict[str, str]]:
    leaks_path = attempt_dir / "leaks.json"
    if not leaks_path.is_file():
        return []
    payload = json.loads(leaks_path.read_text(encoding="utf-8"))
    leaks = payload.get("leaks", [])
    return leaks if isinstance(leaks, list) else []


def grade_attempt(
    suite: Suite,
    task: Task,
    reply: str,
) -> Dict[str, Any]:
    answer, format_error = suite.parse_answer(reply)
    entry: Dict[str, Any] = {
        "format_error": format_error,
    }
    if answer is None:
        entry.update(
            {
                "score": 0.0,
                "solved": False,
                "dimensions": {},
                "expected": task.expected,
                "actual": {},
            }
        )
        return entry

    scored = suite.score(task, answer)
    entry.update(
        {
            "score": scored.score,
            "solved": scored.solved,
            "dimensions": scored.dimensions,
            "expected": scored.expected,
            "actual": scored.actual,
        }
    )
    return entry


def grade_run(suite: Suite, suite_name: str, run_id: str) -> Dict[str, Any]:
    run_dir = run_dir_for(suite_name, run_id)
    if not run_dir.is_dir():
        raise RuntimeError(f"Run directory not found: {run_dir}")

    tasks_by_id = {task.id: task for task in suite.list_tasks()}
    attempts: List[Dict[str, Any]] = []

    for reply_path in sorted(run_dir.rglob("reply.md")):
        parts = reply_path.relative_to(run_dir).parts
        if len(parts) < 3:
            continue
        agent, task_id, attempt_dir = parts[0], parts[1], parts[2]
        attempt_num = attempt_dir.replace("attempt-", "")
        task = tasks_by_id.get(task_id)
        if task is None:
            continue

        reply = load_reply(reply_path)
        graded = grade_attempt(suite, task, reply)
        leaks = load_leaks(reply_path.parent)
        tainted = bool(leaks)
        attempts.append(
            {
                "task_id": task_id,
                "agent": agent,
                "attempt": int(attempt_num) if attempt_num.isdigit() else attempt_dir,
                "reply_path": str(reply_path),
                "tainted": tainted,
                "leak_count": len(leaks),
                "leaks": leaks,
                **graded,
            }
        )

    summary = summarize_attempts(suite, attempts)
    return {"run_id": run_id, "suite": suite_name, "attempts": attempts, "summary": summary}


def grade_smoke(suite: Suite) -> Dict[str, Any]:
    attempts: List[Dict[str, Any]] = []
    for task in suite.list_tasks():
        answer = suite.smoke_answer(task)
        scored = suite.score(task, answer)
        attempts.append(
            {
                "task_id": task.id,
                "agent": "smoke",
                "attempt": 1,
                "format_error": None,
                "score": scored.score,
                "solved": scored.solved,
                "dimensions": scored.dimensions,
                "expected": scored.expected,
                "actual": scored.actual,
            }
        )
    return {"attempts": attempts, "summary": summarize_attempts(suite, attempts)}


def summarize_attempts(suite: Suite, attempts: List[Dict[str, Any]]) -> Dict[str, Any]:
    by_agent: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for attempt in attempts:
        by_agent[attempt["agent"]].append(attempt)

    agent_stats: Dict[str, Any] = {}
    for agent, rows in sorted(by_agent.items()):
        solved = sum(1 for row in rows if row.get("solved"))
        format_failures = sum(1 for row in rows if row.get("format_error"))
        tainted = sum(1 for row in rows if row.get("tainted"))
        clean_rows = [row for row in rows if not row.get("tainted")]
        scores = [row.get("score", 0.0) for row in rows]
        clean_scores = [row.get("score", 0.0) for row in clean_rows]
        clean_solved = sum(1 for row in clean_rows if row.get("solved"))
        agent_stats[agent] = {
            "attempts": len(rows),
            "solved": solved,
            "solve_rate": round(solved / len(rows), 4) if rows else 0.0,
            "mean_score": round(sum(scores) / len(scores), 4) if scores else 0.0,
            "format_failures": format_failures,
            "tainted": tainted,
            "clean_attempts": len(clean_rows),
            "clean_solved": clean_solved,
            "clean_solve_rate": round(clean_solved / len(clean_rows), 4) if clean_rows else 0.0,
            "clean_mean_score": round(sum(clean_scores) / len(clean_scores), 4) if clean_scores else 0.0,
        }

    grouped: Dict[str, Dict[str, Dict[str, int]]] = {}
    for field in suite.group_by:
        grouped[field] = defaultdict(lambda: {"attempts": 0, "solved": 0})

    tasks_by_id = {task.id: task for task in suite.list_tasks()}
    for row in attempts:
        task = tasks_by_id.get(row["task_id"])
        if task is None:
            continue
        for field in suite.group_by:
            key = str(task.expected.get(field, "unknown"))
            grouped[field][key]["attempts"] += 1
            if row.get("solved"):
                grouped[field][key]["solved"] += 1

    grouped_summary = {
        field: dict(values) for field, values in grouped.items()
    }

    agent_comparison = _agent_comparison(agent_stats)

    return {
        "agents": agent_stats,
        "grouped": grouped_summary,
        "agent_comparison": agent_comparison,
    }


def _agent_comparison(agent_stats: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    real_agents = [name for name in agent_stats if name != "smoke"]
    if len(real_agents) < 2:
        return None
    baseline = real_agents[0]
    baseline_stats = agent_stats[baseline]
    deltas: Dict[str, Any] = {}
    for agent in real_agents[1:]:
        stats = agent_stats[agent]
        deltas[agent] = {
            "baseline": baseline,
            "solve_rate_delta": round(
                stats["solve_rate"] - baseline_stats["solve_rate"],
                4,
            ),
            "mean_score_delta": round(
                stats["mean_score"] - baseline_stats["mean_score"],
                4,
            ),
        }
    return {"baseline": baseline, "deltas": deltas}


def render_report(scores: Dict[str, Any]) -> str:
    summary = scores["summary"]
    suite_name = scores.get("suite", "unknown")
    lines = [
        f"# Benchmark Report — {suite_name}",
        "",
        f"- Run id: `{scores['run_id']}`",
        "",
        "## Agent Summary",
        "",
        "| Agent | Attempts | Solved | Solve Rate | Mean Score | Tainted | Clean Solve Rate | Clean Mean Score | Format Failures |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for agent, stats in sorted(summary["agents"].items()):
        lines.append(
            f"| {agent} | {stats['attempts']} | {stats['solved']} | "
            f"{stats['solve_rate']:.2%} | {stats['mean_score']:.3f} | "
            f"{stats.get('tainted', 0)} | {stats.get('clean_solve_rate', 0.0):.2%} | "
            f"{stats.get('clean_mean_score', 0.0):.3f} | {stats['format_failures']} |"
        )

    comparison = summary.get("agent_comparison")
    if comparison:
        lines.extend(["", "## Agent Comparison", ""])
        baseline = comparison["baseline"]
        lines.append(f"Baseline agent: `{baseline}`")
        for agent, delta in sorted(comparison["deltas"].items()):
            lines.append(
                f"- **{agent}** vs {baseline}: "
                f"solve rate {delta['solve_rate_delta']:+.2%}, "
                f"mean score {delta['mean_score_delta']:+.3f}"
            )

    for field, values in sorted(summary.get("grouped", {}).items()):
        lines.extend(["", f"## By {field.replace('_', ' ').title()}", ""])
        lines.append(f"| {field.title()} | Attempts | Solved |")
        lines.append("| --- | ---: | ---: |")
        for key, stats in sorted(values.items()):
            lines.append(f"| {key} | {stats['attempts']} | {stats['solved']} |")

    lines.extend(["", "## Per Task", "", "| Task | Agent | Attempt | Score | Solved | Tainted | Format |"])
    lines.append("| --- | --- | ---: | ---: | --- | --- | --- |")
    for attempt in scores["attempts"]:
        lines.append(
            f"| {attempt['task_id']} | {attempt['agent']} | {attempt['attempt']} | "
            f"{attempt.get('score', 0.0):.3f} | {attempt.get('solved', False)} | "
            f"{attempt.get('tainted', False)} | {attempt.get('format_error') or '-'} |"
        )
    lines.append("")
    return "\n".join(lines)


def write_grade_outputs(
    suite: Suite,
    suite_name: str,
    run_id: str,
    scores: Dict[str, Any],
) -> tuple[Path, Path]:
    run_dir = run_dir_for(suite_name, run_id)
    scores_path = run_dir / "scores.json"
    report_path = run_dir / "report.md"
    scores_path.write_text(json.dumps(scores, indent=2) + "\n", encoding="utf-8")
    report_path.write_text(render_report(scores), encoding="utf-8")
    return scores_path, report_path


def scores_path_for(suite_name: str, run_id: str) -> Path:
    return run_dir_for(suite_name, run_id) / "scores.json"


def load_scores(suite_name: str, run_id: str) -> Dict[str, Any]:
    path = scores_path_for(suite_name, run_id)
    if not path.is_file():
        raise RuntimeError(
            f"scores.json not found: {path}\n"
            f"Grade first: python3 benchmarks/bench.py grade "
            f"--suite {suite_name} --run-id {run_id}"
        )
    return json.loads(path.read_text(encoding="utf-8"))


def list_graded_runs(suite_name: Optional[str] = None) -> List[Dict[str, str]]:
    """Return graded runs (those with scores.json), newest first."""
    runs_root = BENCHMARKS_ROOT / "runs"
    if not runs_root.is_dir():
        return []

    suite_dirs = (
        [runs_root / suite_name]
        if suite_name
        else sorted(p for p in runs_root.iterdir() if p.is_dir())
    )
    found: List[Dict[str, str]] = []
    for suite_dir in suite_dirs:
        if not suite_dir.is_dir():
            continue
        for run_dir in suite_dir.iterdir():
            if not run_dir.is_dir():
                continue
            scores = run_dir / "scores.json"
            if scores.is_file():
                found.append(
                    {
                        "suite": suite_dir.name,
                        "run_id": run_dir.name,
                        "path": str(scores),
                        "mtime": str(scores.stat().st_mtime),
                    }
                )
    found.sort(key=lambda row: float(row["mtime"]), reverse=True)
    return found


def format_scores_cli(scores: Dict[str, Any], *, detailed: bool = False) -> str:
    """Pretty-print scores.json for the terminal."""
    summary = scores.get("summary", {})
    agents = summary.get("agents", {})
    lines = [
        f"Suite:  {scores.get('suite', '?')}",
        f"Run:    {scores.get('run_id', '?')}",
        "",
        "Agent Summary",
        f"  {'Agent':<12} {'Solved':>10} {'Rate':>8} {'Mean':>8} {'Taint':>6} {'FmtFail':>8}",
        f"  {'-'*12} {'-'*10} {'-'*8} {'-'*8} {'-'*6} {'-'*8}",
    ]
    for agent, stats in sorted(agents.items()):
        solved = f"{stats.get('solved', 0)}/{stats.get('attempts', 0)}"
        lines.append(
            f"  {agent:<12} {solved:>10} "
            f"{stats.get('solve_rate', 0.0) * 100:>7.1f}% "
            f"{stats.get('mean_score', 0.0):>8.3f} "
            f"{stats.get('tainted', 0):>6} "
            f"{stats.get('format_failures', 0):>8}"
        )

    comparison = summary.get("agent_comparison")
    if comparison:
        lines.extend(["", f"Comparison (baseline: {comparison['baseline']})"])
        for agent, delta in sorted(comparison.get("deltas", {}).items()):
            lines.append(
                f"  {agent}: solve {delta['solve_rate_delta']:+.1%}, "
                f"mean {delta['mean_score_delta']:+.3f}"
            )

    for field, values in sorted(summary.get("grouped", {}).items()):
        lines.extend(["", f"By {field.replace('_', ' ').title()}"])
        for key, stats in sorted(values.items()):
            lines.append(
                f"  {key:<24} {stats.get('solved', 0)}/{stats.get('attempts', 0)} solved"
            )

    attempts = scores.get("attempts", [])
    if detailed and attempts:
        lines.extend(
            [
                "",
                "Per Task",
                f"  {'Task':<32} {'Agent':<10} {'Att':>3} {'Score':>7} {'OK':>3} {'Taint':>5}",
                f"  {'-'*32} {'-'*10} {'-'*3} {'-'*7} {'-'*3} {'-'*5}",
            ]
        )
        for row in attempts:
            ok = "Y" if row.get("solved") else "N"
            taint = "Y" if row.get("tainted") else "-"
            fmt = " !" if row.get("format_error") else ""
            lines.append(
                f"  {row.get('task_id', '?'):<32} "
                f"{row.get('agent', '?'):<10} "
                f"{row.get('attempt', '?'):>3} "
                f"{row.get('score', 0.0):>7.3f} "
                f"{ok:>3} "
                f"{taint:>5}{fmt}"
            )
    elif attempts:
        failed = [a for a in attempts if not a.get("solved")]
        if failed:
            lines.extend(["", f"Unsolved ({len(failed)})"])
            for row in failed[:20]:
                reason = row.get("format_error") or "miss"
                lines.append(
                    f"  {row.get('task_id')} / {row.get('agent')} "
                    f"(score {row.get('score', 0.0):.3f}, {reason})"
                )
            if len(failed) > 20:
                lines.append(f"  ... and {len(failed) - 20} more")

    return "\n".join(lines) + "\n"
