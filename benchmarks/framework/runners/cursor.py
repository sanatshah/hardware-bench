"""cursor-agent runner."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Dict, List, Optional

from framework.runners.base import AgentRunner


class CursorRunner(AgentRunner):
    name = "cursor"
    display_name = "Cursor Agent"
    default_model = "composer-2.5-fast"
    isolate_home = False

    def _find_binary(self) -> str:
        for candidate in ("cursor-agent", "agent"):
            path = shutil.which(candidate)
            if path:
                return path
        raise RuntimeError("cursor-agent not found on PATH")

    def env_overrides(self) -> Dict[str, str]:
        # Default macOS keychain storage races under --concurrency (errSecDuplicateItem).
        # memory + CURSOR_API_KEY keeps auth per-process and allows parallel jobs.
        return {"AGENT_CLI_CREDENTIAL_STORE": "memory"}

    def build_invocation(
        self,
        sandbox: Path,
        prompt_path: Path,
        prompt: str,
        model: str,
    ) -> tuple[List[str], Optional[str], Optional[str]]:
        agent_bin = self._find_binary()
        cmd: List[str] = [
            agent_bin,
            "-p",
            "--output-format",
            "json",
            "--mode",
            "ask",
            "--trust",
            "--model",
            model,
            "--workspace",
            str(sandbox),
        ]
        api_key = os.environ.get("CURSOR_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError(
                "CURSOR_API_KEY is required for the cursor runner "
                "(AGENT_CLI_CREDENTIAL_STORE=memory does not use keychain login)"
            )
        cmd[1:1] = ["--api-key", api_key]
        cmd.append(prompt)
        return cmd, None, None


RUNNER = CursorRunner()
