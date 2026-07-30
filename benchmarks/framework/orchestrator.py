"""Run benchmark eval jobs across tasks, agents, and repeats."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from framework.leakcheck import scan_for_leaks, write_leaks
from framework.log import get_logger
from framework.runners.base import AgentRunner, AgentResult
from framework.suite import Suite, Task

log = get_logger(__name__)
_progress_lock = threading.Lock()

BENCHMARKS_ROOT = Path(__file__).resolve().parents[1]
RUNS_DIR = BENCHMARKS_ROOT / "runs"
WORK_DIR = Path(os.environ.get("BENCH_WORK_DIR") or Path(tempfile.gettempdir()) / "veer-bench")


def run_dir_for(suite_name: str, run_id: str) -> Path:
    return RUNS_DIR / suite_name / run_id


def work_dir_for(suite_name: str, run_id: str) -> Path:
    return WORK_DIR / suite_name / run_id


def build_sandbox_path(
    suite_name: str,
    run_id: str,
    agent: str,
    task_id: str,
    attempt: int,
) -> Path:
    token = hashlib.sha1(
        f"{run_id}:{agent}:{task_id}:{attempt}".encode()
    ).hexdigest()[:12]
    return work_dir_for(suite_name, run_id) / token


def attempt_result_dir(
    suite_name: str,
    run_id: str,
    agent: str,
    task_id: str,
    attempt: int,
) -> Path:
    return run_dir_for(suite_name, run_id) / agent / task_id / f"attempt-{attempt}"


def _job_label(task_id: str, agent: str, attempt: int) -> str:
    return f"{task_id} / {agent} / attempt {attempt}"


def run_task_attempt(
    suite: Suite,
    runner: AgentRunner,
    task: Task,
    suite_name: str,
    run_id: str,
    agent: str,
    model: str,
    attempt: int,
    timeout_sec: int,
    job_index: int,
    job_total: int,
) -> Dict[str, Any]:
    label = _job_label(task.id, agent, attempt)
    prefix = f"[{job_index}/{job_total}] {label}"

    sandbox = build_sandbox_path(suite_name, run_id, agent, task.id, attempt)
    sandbox.mkdir(parents=True, exist_ok=True)

    log.info("%s — building sandbox", prefix)
    suite.build_sandbox(task, sandbox)
    suite.verify_sandbox(task, sandbox)
    prompt = suite.render_prompt(task, sandbox)

    log.info(
        "%s — invoking %s (model=%s, timeout=%ds)",
        prefix,
        runner.display_name or agent,
        model,
        timeout_sec,
    )
    agent_result = runner.run(sandbox, prompt, model, timeout_sec)

    attempt_dir = attempt_result_dir(suite_name, run_id, agent, task.id, attempt)
    attempt_dir.mkdir(parents=True, exist_ok=True)
    (attempt_dir / "prompt.md").write_text(prompt, encoding="utf-8")
    (attempt_dir / "reply.md").write_text(agent_result.reply + "\n", encoding="utf-8")
    (attempt_dir / "agent.json").write_text(
        json.dumps(_agent_payload(agent_result), indent=2) + "\n",
        encoding="utf-8",
    )
    (attempt_dir / "answer.json").write_text(
        json.dumps({"raw_reply": agent_result.reply}, indent=2) + "\n",
        encoding="utf-8",
    )

    leaks = scan_for_leaks(
        reply=agent_result.reply,
        agent_output=agent_result.stdout,
        sandbox=sandbox,
        task_id=task.id,
    )
    write_leaks(attempt_dir / "leaks.json", leaks)
    if leaks:
        log.warning(
            "%s — %d context leak(s) detected: %s",
            prefix,
            len(leaks),
            ", ".join(f"{item['kind']}:{item['detail'][:60]}" for item in leaks[:3]),
        )

    status = "ok" if agent_result.exit_code == 0 else f"exit {agent_result.exit_code}"
    reply_len = len(agent_result.reply.strip())
    log.info(
        "%s — done (%s, %.1fs, reply %d chars)",
        prefix,
        status,
        agent_result.elapsed_sec,
        reply_len,
    )
    if agent_result.exit_code != 0 and agent_result.stderr.strip():
        log.warning("%s — stderr: %s", prefix, agent_result.stderr.strip()[:500])

    return {
        "task_id": task.id,
        "agent": agent,
        "model": model,
        "attempt": attempt,
        "sandbox": str(sandbox),
        "artifact_dir": str(attempt_dir),
        "agent_exit_code": agent_result.exit_code,
        "elapsed_sec": agent_result.elapsed_sec,
        "reply_path": str(attempt_dir / "reply.md"),
        "tainted": bool(leaks),
        "leak_count": len(leaks),
    }


def _agent_payload(result: AgentResult) -> Dict[str, Any]:
    payload = {
        "exit_code": result.exit_code,
        "elapsed_sec": result.elapsed_sec,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "command": result.command,
        "shell_command": result.shell_command,
        "reply": result.reply,
    }
    if result.parsed is not None:
        payload["json"] = result.parsed
    return payload


def run_eval(
    suite: Suite,
    suite_name: str,
    tasks: List[Task],
    agents: List[Tuple[AgentRunner, str]],
    repeats: int,
    concurrency: int,
    timeout_sec: int,
    run_id: Optional[str] = None,
) -> Path:
    run_id = run_id or time.strftime("%Y%m%d-%H%M%S")
    run_root = run_dir_for(suite_name, run_id)
    run_root.mkdir(parents=True, exist_ok=True)

    jobs: List[Tuple[Task, str, AgentRunner, str, int]] = []
    for task in tasks:
        for runner, model in agents:
            for attempt in range(1, repeats + 1):
                jobs.append((task, runner.name, runner, model, attempt))

    job_total = len(jobs)
    agent_summary = ", ".join(f"{runner.name} ({model})" for runner, model in agents)
    log.info(
        "Starting run %s/%s — %d tasks, %d jobs, agents: %s, repeats=%d, concurrency=%d",
        suite_name,
        run_id,
        len(tasks),
        job_total,
        agent_summary,
        repeats,
        concurrency,
    )
    log.info("Results: %s", run_root)
    log.info("Sandboxes: %s (work root: %s)", work_dir_for(suite_name, run_id), WORK_DIR)

    results: List[Dict[str, Any]] = []
    completed = 0
    failed = 0
    started = time.time()

    with ThreadPoolExecutor(max_workers=max(1, concurrency)) as pool:
        futures = {}
        for job_index, (task, agent, runner, model, attempt) in enumerate(jobs, start=1):
            future = pool.submit(
                run_task_attempt,
                suite,
                runner,
                task,
                suite_name,
                run_id,
                agent,
                model,
                attempt,
                timeout_sec,
                job_index,
                job_total,
            )
            futures[future] = (task.id, agent, attempt, job_index)

        for future in as_completed(futures):
            task_id, agent, attempt, job_index = futures[future]
            label = _job_label(task_id, agent, attempt)
            try:
                results.append(future.result())
            except Exception as err:  # noqa: BLE001
                failed += 1
                log.error("[%d/%d] %s — failed: %s", job_index, job_total, label, err)
                results.append(
                    {
                        "task_id": task_id,
                        "agent": agent,
                        "attempt": attempt,
                        "error": str(err),
                    }
                )
            with _progress_lock:
                completed += 1
                if completed % max(1, job_total // 10) == 0 or completed == job_total:
                    log.info("Progress: %d/%d jobs complete", completed, job_total)

    elapsed = time.time() - started
    tainted_count = sum(1 for item in results if item.get("tainted"))
    log.info(
        "Run complete: %s (%d jobs, %d errors, %d tainted, %.1fs total)",
        run_root,
        job_total,
        failed,
        tainted_count,
        elapsed,
    )

    manifest = {
        "run_id": run_id,
        "suite": suite_name,
        "work_dir": str(work_dir_for(suite_name, run_id)),
        "agents": [
            {"name": runner.name, "model": model} for runner, model in agents
        ],
        "repeats": repeats,
        "tasks": [task.id for task in tasks],
        "tainted_attempts": tainted_count,
        "attempts": sorted(
            results,
            key=lambda item: (item.get("task_id", ""), item.get("agent", ""), item.get("attempt", 0)),
        ),
    }
    (run_root / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    return run_root
