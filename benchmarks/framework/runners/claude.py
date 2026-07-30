"""Claude Code runner."""

from __future__ import annotations

import shlex
import shutil
from pathlib import Path
from typing import List, Optional

from framework.runners.base import AgentRunner


class ClaudeRunner(AgentRunner):
    name = "claude"
    display_name = "Claude Code"
    default_model = "sonnet"
    # On macOS the OAuth token lives in the login keychain, which is resolved
    # relative to $HOME, so a synthetic HOME reports "Not logged in".
    isolate_home = False

    def build_invocation(
        self,
        sandbox: Path,
        prompt_path: Path,
        prompt: str,
        model: str,
    ) -> tuple[List[str], Optional[str], Optional[str]]:
        prompt_q = shlex.quote(str(prompt_path))
        sandbox_q = shlex.quote(str(sandbox))
        model_q = shlex.quote(model)

        claude_bin = shutil.which("claude")
        if claude_bin:
            cmd = [
                claude_bin,
                "-p",
                "--output-format",
                "json",
                "--model",
                model,
                "--allowed-tools",
                "Read",
                "Glob",
                "Grep",
            ]
            return cmd, None, prompt

        shell_cmd = (
            f"zsh -c 'cd {sandbox_q} && claude -p --output-format json "
            f"--model {model_q} --allowed-tools Read Glob Grep < {prompt_q}'"
        )
        return [], shell_cmd, None


RUNNER = ClaudeRunner()
