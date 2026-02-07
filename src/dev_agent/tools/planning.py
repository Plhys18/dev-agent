from __future__ import annotations

import json
from typing import Any

from dev_agent.tools.base import Tool


class PlanningTool(Tool):
    """Task planning and tracking for multi-step work."""

    def __init__(self) -> None:
        self._tasks: list[dict[str, Any]] = []

    @property
    def name(self) -> str:
        return "planning"

    @property
    def description(self) -> str:
        return (
            "Create and manage a task plan for multi-step work. "
            "Use this to break down complex tasks into steps, "
            "track progress, and stay organized. "
            "Actions: 'set' replaces the full plan, 'update' changes a task's status."
        )

    @property
    def input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["set", "update", "get"],
                    "description": "'set' to create/replace plan, 'update' to change a task status, 'get' to view current plan",
                },
                "tasks": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "integer"},
                            "description": {"type": "string"},
                            "status": {
                                "type": "string",
                                "enum": ["pending", "in_progress", "done", "skipped"],
                            },
                        },
                        "required": ["id", "description", "status"],
                    },
                    "description": "Full task list (required for 'set' action)",
                },
                "task_id": {
                    "type": "integer",
                    "description": "Task ID to update (for 'update' action)",
                },
                "status": {
                    "type": "string",
                    "enum": ["pending", "in_progress", "done", "skipped"],
                    "description": "New status (for 'update' action)",
                },
            },
            "required": ["action"],
        }

    def execute(self, action: str, **kwargs: Any) -> str:
        if action == "set":
            tasks = kwargs.get("tasks", [])
            if not tasks:
                return "Error: 'set' requires a 'tasks' list."
            self._tasks = tasks
            return self._format_plan("Plan created")

        elif action == "update":
            task_id = kwargs.get("task_id")
            status = kwargs.get("status")
            if task_id is None or status is None:
                return "Error: 'update' requires 'task_id' and 'status'."
            for task in self._tasks:
                if task["id"] == task_id:
                    task["status"] = status
                    return self._format_plan(
                        f"Updated task {task_id} to '{status}'"
                    )
            return f"Error: Task {task_id} not found."

        elif action == "get":
            if not self._tasks:
                return "No plan exists yet. Use 'set' to create one."
            return self._format_plan("Current plan")

        return f"Error: Unknown action '{action}'."

    def _format_plan(self, header: str) -> str:
        status_icons = {
            "pending": "[ ]",
            "in_progress": "[~]",
            "done": "[x]",
            "skipped": "[-]",
        }

        lines = [f"{header}:"]
        for task in self._tasks:
            icon = status_icons.get(task["status"], "[ ]")
            lines.append(f"  {icon} {task['id']}. {task['description']}")

        done = sum(1 for t in self._tasks if t["status"] == "done")
        total = len(self._tasks)
        lines.append(f"\nProgress: {done}/{total}")

        return "\n".join(lines)

    def get_current_plan(self) -> str | None:
        """Return current plan summary for injection into system prompt."""
        if not self._tasks:
            return None
        return self._format_plan("Active plan")
