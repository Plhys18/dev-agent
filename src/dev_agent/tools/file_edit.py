from __future__ import annotations

import ast
import os
import subprocess
from typing import Any

from dev_agent.tools.base import Tool


class FileEditTool(Tool):
    """Search-and-replace file editing with syntax validation."""

    def __init__(self, workdir: str) -> None:
        self._workdir = workdir

    @property
    def name(self) -> str:
        return "edit_file"

    @property
    def description(self) -> str:
        return (
            "Edit a file using search-and-replace. You MUST read the file first "
            "to know the exact content to replace. The old_string must match "
            "exactly (including whitespace and indentation). "
            "For Python files, edits that introduce syntax errors are rejected."
        )

    @property
    def input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Relative path to the file",
                },
                "old_string": {
                    "type": "string",
                    "description": "Exact string to find and replace",
                },
                "new_string": {
                    "type": "string",
                    "description": "Replacement string",
                },
            },
            "required": ["path", "old_string", "new_string"],
        }

    def execute(self, path: str, old_string: str, new_string: str, **_: Any) -> str:
        full_path = os.path.join(self._workdir, path)

        if not os.path.isfile(full_path):
            return f"Error: File not found: {path}"

        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()

        if old_string == new_string:
            return "Error: old_string and new_string are identical."

        count = content.count(old_string)
        if count == 0:
            return (
                f"Error: old_string not found in {path}. "
                "Make sure it matches exactly, including whitespace and indentation. "
                "Read the file first to see the exact content."
            )
        if count > 1:
            return (
                f"Error: old_string found {count} times in {path}. "
                "Provide more surrounding context to make the match unique."
            )

        new_content = content.replace(old_string, new_string, 1)

        # Syntax validation for Python files
        if path.endswith(".py"):
            error = self._check_python_syntax(new_content)
            if error:
                return (
                    f"Edit rejected: would introduce a syntax error.\n"
                    f"{error}\n"
                    "Fix the new_string and try again."
                )

        with open(full_path, "w", encoding="utf-8") as f:
            f.write(new_content)

        # Show what changed
        old_lines = old_string.count("\n") + 1
        new_lines = new_string.count("\n") + 1
        return (
            f"Successfully edited {path}. "
            f"Replaced {old_lines} line(s) with {new_lines} line(s)."
        )

    def _check_python_syntax(self, content: str) -> str | None:
        """Return error message if content has syntax errors, None if valid."""
        try:
            ast.parse(content)
            return None
        except SyntaxError as e:
            return f"SyntaxError at line {e.lineno}: {e.msg}"
