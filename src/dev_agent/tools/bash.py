from __future__ import annotations

import subprocess
from typing import Any

from dev_agent.tools.base import Tool

TIMEOUT_SECONDS = 120
MAX_OUTPUT_CHARS = 50_000


class BashTool(Tool):
    """Execute shell commands in the project directory."""

    def __init__(self, workdir: str) -> None:
        self._workdir = workdir

    @property
    def name(self) -> str:
        return "bash"

    @property
    def description(self) -> str:
        return (
            "Execute a shell command in the project directory. "
            "Use this for running tests, installing packages, git operations, "
            "building projects, or any CLI tool. "
            "Commands time out after 120 seconds."
        )

    @property
    def input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "The shell command to execute",
                },
            },
            "required": ["command"],
        }

    def execute(self, command: str, **_: Any) -> str:
        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=self._workdir,
                capture_output=True,
                text=True,
                timeout=TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            return f"Error: Command timed out after {TIMEOUT_SECONDS}s: {command}"

        output_parts = []

        if result.stdout:
            stdout = result.stdout
            if len(stdout) > MAX_OUTPUT_CHARS:
                stdout = stdout[:MAX_OUTPUT_CHARS] + f"\n... (truncated, {len(result.stdout)} total chars)"
            output_parts.append(f"stdout:\n{stdout}")

        if result.stderr:
            stderr = result.stderr
            if len(stderr) > MAX_OUTPUT_CHARS:
                stderr = stderr[:MAX_OUTPUT_CHARS] + f"\n... (truncated, {len(result.stderr)} total chars)"
            output_parts.append(f"stderr:\n{stderr}")

        if not output_parts:
            output_parts.append("(no output)")

        exit_info = f"Exit code: {result.returncode}"
        return f"{exit_info}\n\n" + "\n\n".join(output_parts)
