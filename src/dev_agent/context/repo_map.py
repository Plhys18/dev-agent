from __future__ import annotations

import ast
import os
from dataclasses import dataclass, field

SKIP_DIRS = {
    ".git", ".svn", ".hg",
    "node_modules", "__pycache__", ".mypy_cache", ".pytest_cache",
    ".venv", "venv", ".env",
    "dist", "build", ".eggs", ".tox",
    ".ruff_cache",
}


@dataclass
class Symbol:
    name: str
    kind: str  # function, class, method
    line: int
    signature: str


@dataclass
class FileInfo:
    path: str
    symbols: list[Symbol] = field(default_factory=list)
    imports: list[str] = field(default_factory=list)


class RepoMap:
    """Build a structural map of the repository using AST parsing.

    Extracts function/class definitions and imports from Python files
    to give the agent a high-level understanding of the codebase
    without reading every file in full.
    """

    def __init__(self, workdir: str) -> None:
        self._workdir = workdir

    def build(self) -> list[FileInfo]:
        """Scan the repo and extract structure from all Python files."""
        files = []

        for dirpath, dirnames, filenames in os.walk(self._workdir):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]

            for filename in filenames:
                if not filename.endswith(".py"):
                    continue

                filepath = os.path.join(dirpath, filename)
                rel_path = os.path.relpath(filepath, self._workdir)
                info = self._parse_python_file(rel_path, filepath)
                if info:
                    files.append(info)

        return files

    def format(self, files: list[FileInfo] | None = None) -> str:
        """Format the repo map as a concise string for the LLM context."""
        if files is None:
            files = self.build()

        if not files:
            return "No Python files found in the repository."

        lines = ["Repository structure:\n"]

        for f in sorted(files, key=lambda x: x.path):
            lines.append(f"## {f.path}")

            if f.imports:
                imports_str = ", ".join(f.imports[:10])
                if len(f.imports) > 10:
                    imports_str += f" (+{len(f.imports) - 10} more)"
                lines.append(f"  imports: {imports_str}")

            for sym in f.symbols:
                prefix = "  " if sym.kind != "method" else "    "
                lines.append(f"{prefix}{sym.kind}: {sym.signature}  (L{sym.line})")

            lines.append("")

        return "\n".join(lines)

    def _parse_python_file(self, rel_path: str, full_path: str) -> FileInfo | None:
        try:
            with open(full_path, "r", encoding="utf-8") as f:
                source = f.read()
        except (PermissionError, OSError):
            return None

        try:
            tree = ast.parse(source)
        except SyntaxError:
            return FileInfo(path=rel_path)

        info = FileInfo(path=rel_path)
        info.imports = self._extract_imports(tree)

        for node in ast.iter_child_nodes(tree):
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                info.symbols.append(
                    Symbol(
                        name=node.name,
                        kind="function",
                        line=node.lineno,
                        signature=self._format_func_signature(node),
                    )
                )
            elif isinstance(node, ast.ClassDef):
                info.symbols.append(
                    Symbol(
                        name=node.name,
                        kind="class",
                        line=node.lineno,
                        signature=node.name,
                    )
                )
                # Extract methods
                for item in ast.iter_child_nodes(node):
                    if isinstance(item, ast.FunctionDef | ast.AsyncFunctionDef):
                        info.symbols.append(
                            Symbol(
                                name=f"{node.name}.{item.name}",
                                kind="method",
                                line=item.lineno,
                                signature=self._format_func_signature(item),
                            )
                        )

        return info

    def _extract_imports(self, tree: ast.Module) -> list[str]:
        imports = []
        for node in ast.iter_child_nodes(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                imports.append(module)
        return imports

    def _format_func_signature(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
        args = []
        for arg in node.args.args:
            name = arg.arg
            if arg.annotation:
                name += f": {ast.unparse(arg.annotation)}"
            args.append(name)

        sig = f"{node.name}({', '.join(args)})"

        if node.returns:
            sig += f" -> {ast.unparse(node.returns)}"

        if isinstance(node, ast.AsyncFunctionDef):
            sig = f"async {sig}"

        return sig
