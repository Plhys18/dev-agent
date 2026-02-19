from __future__ import annotations

import anthropic
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from dev_agent.context.manager import ContextManager
from dev_agent.context.repo_map import RepoMap
from dev_agent.tools import ToolRegistry, create_default_registry
from dev_agent.tools.planning import PlanningTool

console = Console()

MAX_TURNS = 200

SYSTEM_PROMPT = """\
You are an expert software engineer working in a project directory.
You have access to tools for reading, writing, editing files, running shell \
commands, searching code, and planning tasks.

## Guidelines

- Before editing a file, always read it first to understand the current content.
- Use search (grep) and list_dir to understand the codebase before making changes.
- For complex tasks, create a plan first using the planning tool, then work \
through it step by step.
- When writing code, follow the existing style and conventions in the project.
- After making changes, run relevant tests to verify correctness.
- If a test fails, read the error carefully, fix the issue, and re-run.
- Keep your changes minimal and focused. Don't refactor code you weren't asked to change.
- If you're unsure about something, explain your reasoning and ask.

## Edit guidelines

- The edit_file tool uses search-and-replace. The old_string must match exactly.
- Include enough context in old_string to make the match unique.
- For Python files, edits with syntax errors are automatically rejected.
- Prefer edit_file over write_file for existing files.

## Planning

- For multi-step tasks, start by creating a plan with the planning tool.
- Update task status as you work through each step.
- This helps you stay organized and avoid losing track of progress.\
"""


class Agent:
    """Core agent loop: think, act, observe, repeat.

    The agent receives a task, builds context about the repository,
    and uses tools to accomplish the task autonomously. It continues
    until the task is complete or the turn limit is reached.
    """

    def __init__(
        self,
        api_key: str,
        workdir: str,
        model: str = "claude-sonnet-4-6",
    ) -> None:
        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = model
        self._workdir = workdir
        self._registry = create_default_registry(workdir)
        self._context_mgr = ContextManager(self._client, model)
        self._repo_map = RepoMap(workdir)

    def run(self, task: str) -> str:
        """Run the agent loop for a given task. Returns the final response."""

        # Build repo map for initial context
        console.print(Panel("Building repository map...", style="dim"))
        repo_context = self._repo_map.format()

        # Construct initial message with repo context
        initial_message = f"{task}\n\n---\n\n{repo_context}"

        messages: list[dict] = [
            {"role": "user", "content": initial_message},
        ]

        system = self._build_system_prompt()

        for turn in range(MAX_TURNS):
            # Auto-compact if context is getting large
            if self._context_mgr.should_compact(messages):
                console.print("[dim]Compacting conversation history...[/dim]")
                messages = self._context_mgr.compact(messages, system)

            # Inject current plan into system prompt
            system = self._build_system_prompt()

            # Call the LLM
            response = self._client.messages.create(
                model=self._model,
                max_tokens=8192,
                system=system,
                tools=self._registry.api_specs(),
                messages=messages,
            )

            # Process response
            messages.append({"role": "assistant", "content": response.content})

            # Check for end of turn (no tool use)
            if response.stop_reason == "end_turn":
                final_text = self._extract_text(response.content)
                if final_text:
                    console.print(Panel(final_text, title="Agent", border_style="green"))
                return final_text or "Task completed."

            # Process tool calls
            tool_results = []
            for block in response.content:
                if block.type == "text" and block.text.strip():
                    console.print(f"\n[bold]Agent:[/bold] {block.text}")

                if block.type != "tool_use":
                    continue

                self._print_tool_call(block.name, block.input)
                result = self._registry.execute(block.name, block.input)
                self._print_tool_result(block.name, result)

                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    }
                )

            if tool_results:
                messages.append({"role": "user", "content": tool_results})

        return "Reached maximum turn limit. Task may be incomplete."

    def _build_system_prompt(self) -> str:
        parts = [SYSTEM_PROMPT]

        # Inject current plan if one exists
        planning_tool = self._registry.get("planning")
        if isinstance(planning_tool, PlanningTool):
            plan = planning_tool.get_current_plan()
            if plan:
                parts.append(f"\n\n## Current Plan\n{plan}")

        return "\n".join(parts)

    def _extract_text(self, content: list) -> str | None:
        texts = []
        for block in content:
            if block.type == "text" and block.text.strip():
                texts.append(block.text)
        return "\n".join(texts) if texts else None

    def _print_tool_call(self, name: str, input_data: dict) -> None:
        # Format tool call display
        if name == "bash":
            detail = input_data.get("command", "")
        elif name in ("read_file", "write_file", "edit_file"):
            detail = input_data.get("path", "")
        elif name == "grep":
            detail = input_data.get("pattern", "")
        elif name == "list_dir":
            detail = input_data.get("path", ".")
        elif name == "planning":
            detail = input_data.get("action", "")
        else:
            detail = str(input_data)[:80]

        console.print(f"  [cyan]> {name}[/cyan] {detail}")

    def _print_tool_result(self, name: str, result: str) -> None:
        # Show truncated result
        lines = result.split("\n")
        if len(lines) > 15:
            preview = "\n".join(lines[:12])
            console.print(Text(preview, style="dim"))
            console.print(f"  [dim]... ({len(lines) - 12} more lines)[/dim]")
        else:
            console.print(Text(result, style="dim"))
