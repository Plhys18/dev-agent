from __future__ import annotations

import os
from typing import Any

from dev_agent.tools.base import Tool

MAX_LINES = 2000


class FileReadTool(Tool):
    """Read file contents with optional line range."""

    def __init__(self, workdir: str) -> None:
        self._workdir = workdir

    @property
    def name(self) -> str:
        return "read_file"

    @property
    def description(self) -> str:
        return (
            "Read the contents of a file. Returns numbered lines. "
            "Use offset and limit for large files. "
            "Always read a file before editing it."
        )

    @property
    def input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Relative path to the file from the project root",
                },
                "offset": {
                    "type": "integer",
                    "description": "Starting line number (1-based). Default: 1",
                },
                "limit": {
                    "type": "integer",
                    "description": f"Max lines to read. Default: {MAX_LINES}",
                },
            },
            "required": ["path"],
        }

    def execute(self, path: str, offset: int = 1, limit: int = MAX_LINES, **_: Any) -> str:
        full_path = os.path.join(self._workdir, path)

        if not os.path.isfile(full_path):
            return f"Error: File not found: {path}"

        try:
            with open(full_path, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
        except PermissionError:
            return f"Error: Permission denied: {path}"

        total = len(lines)

        if offset < 1:
            offset = 1

        start = offset - 1
        end = min(start + limit, total)
        selected = lines[start:end]

        numbered = []
        for i, line in enumerate(selected, start=offset):
            numbered.append(f"{i:>6}\t{line.rstrip()}")

        result = "\n".join(numbered)

        if end < total:
            result += f"\n\n... ({total - end} more lines. Use offset={end + 1} to continue.)"

        return f"File: {path} ({total} lines total, showing {offset}-{end})\n\n{result}"
