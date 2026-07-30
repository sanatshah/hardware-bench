"""Agent runner registry."""

from __future__ import annotations

from typing import Dict, List

from framework.runners.base import AgentRunner
from framework.runners.claude import RUNNER as CLAUDE_RUNNER
from framework.runners.cursor import RUNNER as CURSOR_RUNNER

AGENT_RUNNERS: Dict[str, AgentRunner] = {
    CURSOR_RUNNER.name: CURSOR_RUNNER,
    CLAUDE_RUNNER.name: CLAUDE_RUNNER,
}


def list_runners() -> List[AgentRunner]:
    return [AGENT_RUNNERS[name] for name in sorted(AGENT_RUNNERS)]


def get_runner(name: str) -> AgentRunner:
    if name not in AGENT_RUNNERS:
        available = ", ".join(sorted(AGENT_RUNNERS)) or "(none)"
        raise RuntimeError(f"Unknown agent {name!r}. Available: {available}")
    return AGENT_RUNNERS[name]
