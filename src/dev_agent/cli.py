from __future__ import annotations

import os
import sys

import click
from dotenv import load_dotenv
from rich.console import Console

from dev_agent.agent import Agent

console = Console()


@click.command()
@click.argument("task", required=False)
@click.option(
    "--workdir", "-w",
    default=".",
    help="Project directory to work in (default: current directory).",
)
@click.option(
    "--model", "-m",
    default="claude-sonnet-4-6",
    help="Claude model to use.",
)
def main(task: str | None, workdir: str, model: str) -> None:
    """Autonomous AI dev agent.

    Give it a task in natural language and it will analyze the codebase,
    plan the work, write code, and run tests.

    TASK: What you want the agent to do (e.g., "add input validation to the API")

    If no task is provided, starts in interactive mode.
    """
    load_dotenv()

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        console.print("[red]Error: ANTHROPIC_API_KEY not set.[/red]")
        console.print("Add it to .env or export it.")
        sys.exit(1)

    workdir = os.path.abspath(workdir)
    if not os.path.isdir(workdir):
        console.print(f"[red]Error: Directory not found: {workdir}[/red]")
        sys.exit(1)

    agent = Agent(api_key=api_key, workdir=workdir, model=model)

    if task:
        # Single-shot mode
        agent.run(task)
    else:
        # Interactive mode
        console.print(
            "[bold]Dev Agent[/bold] - interactive mode\n"
            "Type your task, or 'exit' to quit.\n"
        )
        while True:
            try:
                user_input = console.input("[bold green]> [/bold green]")
            except (EOFError, KeyboardInterrupt):
                console.print("\nGoodbye.")
                break

            if user_input.strip().lower() in ("exit", "quit", "q"):
                break

            if not user_input.strip():
                continue

            agent.run(user_input.strip())
            console.print()


if __name__ == "__main__":
    main()
