from __future__ import annotations

import anthropic

COMPACTION_THRESHOLD = 80_000  # tokens estimate (rough)
CHARS_PER_TOKEN = 4  # rough approximation


class ContextManager:
    """Manage conversation context and auto-compact when it grows too large.

    Tracks the conversation history and compacts it by summarizing
    older turns when approaching the context window limit. This prevents
    the agent from losing coherence on long tasks.
    """

    def __init__(self, client: anthropic.Anthropic, model: str) -> None:
        self._client = client
        self._model = model

    def estimate_tokens(self, messages: list[dict]) -> int:
        """Rough token estimate based on character count."""
        total_chars = 0
        for msg in messages:
            content = msg.get("content", "")
            if isinstance(content, str):
                total_chars += len(content)
            elif isinstance(content, list):
                for block in content:
                    if isinstance(block, dict):
                        total_chars += len(str(block))
                    else:
                        # API response content blocks
                        total_chars += len(str(block))
        return total_chars // CHARS_PER_TOKEN

    def should_compact(self, messages: list[dict]) -> bool:
        return self.estimate_tokens(messages) > COMPACTION_THRESHOLD

    def compact(self, messages: list[dict], system: str) -> list[dict]:
        """Compact conversation history by summarizing older turns.

        Keeps the first message (original task) and last few turns intact.
        Summarizes everything in between.
        """
        if len(messages) <= 6:
            return messages

        # Keep first 2 messages (original task + first response)
        # and last 4 messages (recent context)
        head = messages[:2]
        tail = messages[-4:]
        middle = messages[2:-4]

        if not middle:
            return messages

        # Build a summary of the middle section
        summary_parts = []
        for msg in middle:
            role = msg["role"]
            content = msg.get("content", "")
            if isinstance(content, str) and content.strip():
                # Truncate long content
                text = content[:500] + "..." if len(content) > 500 else content
                summary_parts.append(f"[{role}]: {text}")
            elif isinstance(content, list):
                # Summarize tool use/results
                for block in content:
                    if isinstance(block, dict):
                        if block.get("type") == "tool_use":
                            summary_parts.append(
                                f"[tool call]: {block.get('name', '?')}({str(block.get('input', ''))[:200]})"
                            )
                        elif block.get("type") == "tool_result":
                            result_text = str(block.get("content", ""))[:200]
                            summary_parts.append(f"[tool result]: {result_text}")

        summary_text = "\n".join(summary_parts)

        # Ask the LLM to create a concise summary
        summary_response = self._client.messages.create(
            model=self._model,
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": (
                        "Summarize the following conversation history concisely. "
                        "Focus on: what was accomplished, key decisions made, "
                        "files modified, and current state of the task.\n\n"
                        f"{summary_text}"
                    ),
                }
            ],
        )

        summary = summary_response.content[0].text

        # Reconstruct: head + summary + tail
        compacted = head + [
            {
                "role": "user",
                "content": f"[Previous conversation summary]: {summary}",
            },
            {
                "role": "assistant",
                "content": "Understood. I have the context from our previous work. Continuing with the task.",
            },
        ] + tail

        return compacted
