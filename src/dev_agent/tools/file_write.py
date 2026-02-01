from __future__ import annotations

import ast
import os
from typing import Any

from dev_agent.tools.base import Tool


class FileWriteTool(Tool):
    """Create new files or overwrite existing ones."""

    def __init__(self, workdir: str) -> None:
        self._workdir = workdir

    @property
    def name(self) -> str:
        return "write_file"

    @property
    def description(self) -> str:
        return (
            "Create a new file or overwrite an existing one. "
            "Use this for creating new files. For modifying existing files, "
            "prefer edit_file instead. Parent directories are created automatically."
        )

    @property
    def input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Relative path for the file",
                },
                "content": {
                    "type": "string",
                    "description": "Full content to write",
                },
            },
            "required": ["path", "content"],
        }

    def execute(self, path: str, content: str, **_: Any) -> str:
        full_path = os.path.join(self._workdir, path)

        # Validate Python syntax before writing
        if path.endswith(".py"):
            try:
                ast.parse(content)
            except SyntaxError as e:
                return (
                    f"Write rejected: content has a syntax error.\n"
                    f"SyntaxError at line {e.lineno}: {e.msg}\n"
                    "Fix the content and try again."
                )

        os.makedirs(os.path.dirname(full_path), exist_ok=True)

        existed = os.path.isfile(full_path)

        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)

        line_count = content.count("\n") + 1
        action = "Overwrote" if existed else "Created"
        return f"{action} {path} ({line_count} lines)."
