from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class Tool(ABC):
    """Base class for all agent tools.

    Each tool exposes a name, description, and JSON schema for its parameters.
    The agent loop calls execute() when the LLM invokes a tool.
    """

    @property
    @abstractmethod
    def name(self) -> str: ...

    @property
    @abstractmethod
    def description(self) -> str: ...

    @property
    @abstractmethod
    def input_schema(self) -> dict[str, Any]: ...

    @abstractmethod
    def execute(self, **kwargs: Any) -> str:
        """Execute the tool and return a string result for the LLM."""
        ...

    def to_api_spec(self) -> dict[str, Any]:
        """Convert to Anthropic API tool spec."""
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }


class ToolRegistry:
    """Registry that holds available tools and dispatches calls."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def execute(self, name: str, input_data: dict[str, Any]) -> str:
        tool = self._tools.get(name)
        if not tool:
            return f"Error: Unknown tool '{name}'. Available: {list(self._tools.keys())}"
        try:
            return tool.execute(**input_data)
        except Exception as e:
            return f"Error executing {name}: {e}"

    def api_specs(self) -> list[dict[str, Any]]:
        return [t.to_api_spec() for t in self._tools.values()]
