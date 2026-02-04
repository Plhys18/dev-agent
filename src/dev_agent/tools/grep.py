from __future__ import annotations

import os
import re
from typing import Any

from dev_agent.tools.base import Tool

MAX_RESULTS = 50

# Directories to always skip
SKIP_DIRS = {
    ".git", ".svn", ".hg",
    "node_modules", "__pycache__", ".mypy_cache", ".pytest_cache",
    ".venv", "venv", ".env",
    "dist", "build", ".eggs",
    ".ruff_cache", ".tox",
}

# Binary extensions to skip
SKIP_EXTENSIONS = {
    ".pyc", ".pyo", ".so", ".dylib", ".dll",
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".svg",
    ".woff", ".woff2", ".ttf", ".eot",
    ".zip", ".tar", ".gz", ".bz2",
    ".exe", ".bin", ".dat",
    ".pdf", ".doc", ".docx",
}


class GrepTool(Tool):
    """Search file contents using regex."""

    def __init__(self, workdir: str) -> None:
        self._workdir = workdir

    @property
    def name(self) -> str:
        return "grep"

    @property
    def description(self) -> str:
        return (
            "Search file contents using a regex pattern. "
            "Returns matching lines with file paths and line numbers. "
            "Use this to find function definitions, usages, imports, etc. "
            "Optionally filter by file extension (e.g., '.py', '.js')."
        )

    @property
    def input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "pattern": {
                    "type": "string",
                    "description": "Regex pattern to search for",
                },
                "file_extension": {
                    "type": "string",
                    "description": "Filter by extension, e.g. '.py' (optional)",
                },
                "path": {
                    "type": "string",
                    "description": "Subdirectory to search in (optional, defaults to project root)",
                },
            },
            "required": ["pattern"],
        }

    def execute(
        self, pattern: str, file_extension: str | None = None, path: str = ".", **_: Any
    ) -> str:
        search_root = os.path.join(self._workdir, path)

        if not os.path.isdir(search_root):
            return f"Error: Directory not found: {path}"

        try:
            regex = re.compile(pattern)
        except re.error as e:
            return f"Error: Invalid regex pattern: {e}"

        matches = []

        for dirpath, dirnames, filenames in os.walk(search_root):
            # Skip hidden and known non-source dirs
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]

            for filename in filenames:
                _, ext = os.path.splitext(filename)
                if ext in SKIP_EXTENSIONS:
                    continue
                if file_extension and ext != file_extension:
                    continue

                filepath = os.path.join(dirpath, filename)
                rel_path = os.path.relpath(filepath, self._workdir)

                try:
                    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                        for lineno, line in enumerate(f, 1):
                            if regex.search(line):
                                matches.append(f"{rel_path}:{lineno}: {line.rstrip()}")
                                if len(matches) >= MAX_RESULTS:
                                    matches.append(
                                        f"\n... (stopped at {MAX_RESULTS} results)"
                                    )
                                    return "\n".join(matches)
                except (PermissionError, OSError):
                    continue

        if not matches:
            return f"No matches found for pattern: {pattern}"

        return f"Found {len(matches)} match(es):\n\n" + "\n".join(matches)
