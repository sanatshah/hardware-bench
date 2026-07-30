"""Agent runner base types and shared subprocess logic."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

_PRESERVED_ENV_KEYS = (
    "PATH",
    "CURSOR_API_KEY",
    "ANTHROPIC_API_KEY",
    "LANG",
    "LC_ALL",
    "TERM",
    "SHELL",
    "TMPDIR",
    "USER",
    "LOGNAME",
)

_CLAUDE_CREDENTIAL_FILES = (
    ".credentials.json",
    "credentials.json",
)


@dataclass
class AgentResult:
    exit_code: int
    elapsed_sec: float
    stdout: str
    stderr: str
    command: List[str]
    parsed: Optional[Dict[str, Any]] = None
    reply: str = ""
    shell_command: Optional[str] = None
    stdin: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)


def _prepare_isolated_home(sandbox: Path, *, isolate_home: bool = True) -> Path:
    home = sandbox / ".agent-home"
    home.mkdir(parents=True, exist_ok=True)
    (home / ".config").mkdir(parents=True, exist_ok=True)

    # Only stage credentials when HOME is actually redirected; otherwise this
    # would copy secrets into a sandbox that leakcheck scans.
    if not isolate_home:
        return home

    real_claude = Path.home() / ".claude"
    if real_claude.is_dir():
        dest_claude = home / ".claude"
        dest_claude.mkdir(parents=True, exist_ok=True)
        for name in _CLAUDE_CREDENTIAL_FILES:
            src = real_claude / name
            if src.is_file():
                shutil.copy2(src, dest_claude / name)

    return home


def _agent_env(home: Path, *, isolate_home: bool = True) -> Dict[str, str]:
    if isolate_home:
        env: Dict[str, str] = {}
        for key in _PRESERVED_ENV_KEYS:
            value = os.environ.get(key)
            if value is not None:
                env[key] = value
        env["HOME"] = str(home)
        env["XDG_CONFIG_HOME"] = str(home / ".config")
        env["USERPROFILE"] = str(home)
        return env

    env = os.environ.copy()
    env["XDG_CONFIG_HOME"] = str(home / ".config")
    (home / ".config").mkdir(parents=True, exist_ok=True)
    return env


class AgentRunner(ABC):
    name: str = ""
    display_name: str = ""
    default_model: str = ""
    # Redirecting HOME hides the CLI's credentials. Runners whose auth cannot
    # survive a synthetic HOME must opt out or they fail before reaching a model.
    isolate_home: bool = True

    def env_overrides(self) -> Dict[str, str]:
        """Extra environment variables for the agent subprocess."""
        return {}

    @abstractmethod
    def build_invocation(
        self,
        sandbox: Path,
        prompt_path: Path,
        prompt: str,
        model: str,
    ) -> tuple[List[str], Optional[str], Optional[str]]:
        """Return (argv, shell_command, stdin).

        When shell_command is set, argv is ignored and the command runs via shell.
        stdin is passed to subprocess when using argv mode.
        """

    def extract_reply(
        self,
        parsed: Optional[Dict[str, Any]],
        stdout: str,
    ) -> str:
        if isinstance(parsed, dict):
            for key in ("result", "reply", "text", "output"):
                value = parsed.get(key)
                if isinstance(value, str) and value.strip():
                    return value
            message = parsed.get("message")
            if isinstance(message, dict):
                content = message.get("content")
                if isinstance(content, str):
                    return content
        return stdout if isinstance(stdout, str) else ""

    def run(
        self,
        sandbox: Path,
        prompt: str,
        model: str,
        timeout_sec: int,
    ) -> AgentResult:
        prompt_path = sandbox / "prompt.md"
        prompt_path.write_text(prompt, encoding="utf-8")

        argv, shell_command, stdin = self.build_invocation(
            sandbox,
            prompt_path,
            prompt,
            model,
        )
        started = time.time()
        isolated_home = _prepare_isolated_home(sandbox, isolate_home=self.isolate_home)
        env = _agent_env(isolated_home, isolate_home=self.isolate_home)
        env.update(self.env_overrides())

        if shell_command:
            completed = subprocess.run(
                shell_command,
                cwd=sandbox,
                capture_output=True,
                text=True,
                timeout=timeout_sec,
                shell=True,
                env=env,
            )
            command = ["sh", "-c", shell_command]
        else:
            completed = subprocess.run(
                argv,
                cwd=sandbox,
                capture_output=True,
                text=True,
                timeout=timeout_sec,
                input=stdin,
                env=env,
            )
            command = argv

        elapsed = time.time() - started
        parsed: Optional[Dict[str, Any]] = None
        if completed.stdout.strip():
            try:
                parsed = json.loads(completed.stdout)
            except json.JSONDecodeError:
                parsed = None

        reply = self.extract_reply(parsed, completed.stdout)
        return AgentResult(
            exit_code=completed.returncode,
            elapsed_sec=round(elapsed, 2),
            stdout=completed.stdout,
            stderr=completed.stderr,
            command=command,
            parsed=parsed,
            reply=reply,
            shell_command=shell_command,
            stdin=stdin,
        )
