from __future__ import annotations

import os
from typing import Any

from dev_agent.tools.base import Tool


class ListDirTool(Tool):
    """List directory contents."""

    def __init__(self, workdir: str) -> None:
        self._workdir = workdir

    @property
    def name(self) -> str:
        return "list_dir"

    @property
    def description(self) -> str:
        return (
            "List files and directories at a given path. "
            "Shows file sizes and distinguishes files from directories. "
            "Use this to understand project structure."
        )

    @property
    def input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Relative path to list (default: project root)",
                },
            },
        }

    def execute(self, path: str = ".", **_: Any) -> str:
        full_path = os.path.join(self._workdir, path)

        if not os.path.isdir(full_path):
            return f"Error: Not a directory: {path}"

        entries = []
        try:
            items = sorted(os.listdir(full_path))
        except PermissionError:
            return f"Error: Permission denied: {path}"

        for item in items:
            if item.startswith(".") and item not in (".env.example", ".gitignore"):
                continue

            item_path = os.path.join(full_path, item)
            if os.path.isdir(item_path):
                entries.append(f"  {item}/")
            else:
                size = os.path.getsize(item_path)
                if size < 1024:
                    size_str = f"{size}B"
                elif size < 1024 * 1024:
                    size_str = f"{size / 1024:.1f}KB"
                else:
                    size_str = f"{size / (1024 * 1024):.1f}MB"
                entries.append(f"  {item}  ({size_str})")

        if not entries:
            return f"Directory {path} is empty."

        return f"Contents of {path}/:\n\n" + "\n".join(entries)
