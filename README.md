# Dev Agent

Autonomous AI coding agent that understands your codebase, plans multi-step tasks, writes code, and self-corrects through test feedback loops.

Built on a simple Think-Act-Observe-Repeat (TAOR) agent loop with Claude's tool-use API. The agent autonomously decides which tools to use, gathers context it needs, and iterates until the task is complete.

## How it works

```
Task (natural language)
    │
    ▼
┌─────────────────────────────────────────────────┐
│                  Agent Loop                      │
│                                                  │
│   ┌──────────┐                                   │
│   │  Think   │  Analyze task + context            │
│   └────┬─────┘                                   │
│        │                                         │
│   ┌────▼─────┐     ┌──────────────────────┐      │
│   │   Act    │────▶│   Tool Execution     │      │
│   └────┬─────┘     │  - read/edit/write   │      │
│        │           │  - bash (tests, git)  │      │
│   ┌────▼─────┐     │  - grep/search       │      │
│   │ Observe  │◀────│  - planning          │      │
│   └────┬─────┘     └──────────────────────┘      │
│        │                                         │
│        └───── repeat until done ─────┘           │
│                                                  │
│   Context: repo map + auto-compaction            │
└─────────────────────────────────────────────────┘
    │
    ▼
  Result
```

## Key design decisions

**Simple loop, smart model.** The orchestration is deliberately minimal (~50 lines). The LLM drives all decisions about what to do next, which tools to call, and when the task is complete. No rigid pipelines or state machines.

**Linter-gated edits.** Every Python file edit is validated with `ast.parse()` before being applied. Edits that introduce syntax errors are rejected, forcing the agent to fix them before they pollute the codebase. Inspired by [SWE-agent's finding](https://swe-agent.com) that 51.7% of raw edits contain errors.

**AST-based repo map.** On startup, the agent parses all Python files to extract function signatures, class definitions, and imports. This gives it a structural understanding of the codebase without reading every file, similar to [Aider's repo map](https://aider.chat/docs/repomap.html).

**Auto-compacting context.** Long-running tasks can exceed the context window. The agent automatically summarizes older conversation turns while preserving the original task and recent context, preventing the "context rot" that degrades agent performance.

**Planning for complex tasks.** The agent can break down multi-step work into a tracked plan, updating task status as it progresses. The current plan is injected into the system prompt so the agent always knows where it stands.

## Features

- **7 built-in tools**: file read/edit/write, bash, grep, list_dir, planning
- **Repo understanding**: AST-based code map with function signatures and imports
- **Self-correcting edits**: syntax validation rejects broken code before it's written
- **Context management**: auto-compaction for long-running tasks
- **Task planning**: structured plans for multi-step work
- **Interactive + single-shot modes**: use as a REPL or one-off CLI
- **Tool registry pattern**: extensible architecture for adding custom tools

## Usage

### Single-shot mode

```bash
# Fix a bug
dev-agent "fix the failing test in test_auth.py"

# Add a feature
dev-agent "add rate limiting to the /api/users endpoint"

# Refactor
dev-agent "extract the database logic from app.py into a separate db.py module"
```

### Interactive mode

```bash
dev-agent
> add input validation to the create_user function
> now write tests for it
> run the tests and fix any failures
```

### Options

```
dev-agent [TASK] [OPTIONS]

Options:
  -w, --workdir PATH    Project directory (default: current dir)
  -m, --model MODEL     Claude model to use (default: claude-sonnet-4-6)
  --help                Show help
```

## Setup

```bash
git clone https://github.com/YOUR_USERNAME/dev-agent.git
cd dev-agent

python -m venv .venv
source .venv/bin/activate
pip install .

cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env
```

## Architecture

```
src/dev_agent/
├── agent.py                 # Core TAOR agent loop
├── cli.py                   # Click CLI (interactive + single-shot)
├── tools/
│   ├── base.py              # Tool ABC + ToolRegistry
│   ├── file_read.py         # Read files with line numbers
│   ├── file_edit.py         # Search-and-replace with syntax validation
│   ├── file_write.py        # Create new files
│   ├── bash.py              # Shell command execution
│   ├── grep.py              # Regex code search
│   ├── list_dir.py          # Directory listing
│   └── planning.py          # Multi-step task planning
└── context/
    ├── repo_map.py          # AST-based repository structure map
    └── manager.py           # Context window auto-compaction
```

| Component | Responsibility |
|-----------|---------------|
| **Agent** | TAOR loop: call LLM, dispatch tools, manage conversation |
| **ToolRegistry** | Register tools, dispatch calls, convert to API specs |
| **Tools** | Individual capabilities (file I/O, bash, search, planning) |
| **RepoMap** | Parse Python ASTs to extract codebase structure |
| **ContextManager** | Estimate token usage, summarize old turns when needed |

## How the agent loop works

```python
# Simplified core loop (actual implementation in agent.py)
while turn < MAX_TURNS:
    response = claude.messages.create(
        system=system_prompt + current_plan,
        tools=registry.api_specs(),
        messages=messages,
    )

    if response.stop_reason == "end_turn":
        return response.text  # Task complete

    for tool_call in response.tool_calls:
        result = registry.execute(tool_call.name, tool_call.input)
        messages.append(tool_result(result))

    if context_manager.should_compact(messages):
        messages = context_manager.compact(messages)
```

## Extending with custom tools

```python
from dev_agent.tools.base import Tool

class MyTool(Tool):
    @property
    def name(self) -> str:
        return "my_tool"

    @property
    def description(self) -> str:
        return "What this tool does"

    @property
    def input_schema(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "param": {"type": "string", "description": "..."}
            },
            "required": ["param"],
        }

    def execute(self, param: str, **kwargs) -> str:
        return "result"

# Register it
registry.register(MyTool())
```

## Tech stack

- **Python 3.11+**
- **Claude API** (Anthropic) with tool use
- **Rich** for terminal output
- **Click** for CLI
- **Pydantic** for configuration
- **ast** (stdlib) for Python code parsing
