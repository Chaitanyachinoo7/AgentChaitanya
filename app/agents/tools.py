from __future__ import annotations

"""
Built-in agent tools. Each function is registered on the pydantic-ai Agent.
Inspired by Agent Zero's approach: tools are the agent's hands.
"""

from pathlib import Path

from app.agents.memory_store import recall_memories, save_memory
from app.config import settings


def get_tool_definitions() -> list[dict]:
    """Return metadata about available tools (for introspection)."""
    return [
        {"name": "save_idea", "description": "Save an idea or note to the inbox"},
        {"name": "save_memory", "description": "Persist a fact/solution/instruction to long-term memory"},
        {"name": "recall_memory", "description": "Retrieve relevant memories"},
        {"name": "read_context", "description": "Read a context-hub file"},
        {"name": "write_context", "description": "Write/append to a context-hub file"},
    ]


def tool_save_idea(title: str, body: str) -> str:
    hub = Path(settings.context_hub_path)
    inbox = hub / "inbox" / "ideas.md"
    inbox.parent.mkdir(parents=True, exist_ok=True)
    existing = inbox.read_text(encoding="utf-8") if inbox.exists() else ""
    inbox.write_text(
        (existing + f"\n\n## {title.strip()}\n\n{body.strip()}\n").lstrip("\n"),
        encoding="utf-8",
    )
    return f"idea '{title}' saved to inbox"


def tool_save_memory(title: str, content: str, kind: str = "fact") -> str:
    mem_id = save_memory(title=title, content=content, kind=kind)  # type: ignore[arg-type]
    return f"memory saved: {mem_id}"


def tool_recall_memory(query: str = "", limit: int = 5) -> str:
    memories = recall_memories(limit=limit)
    if not memories:
        return "no memories found"
    lines = [f"[{m['kind']}] {m['title']}: {m['content'][:120]}" for m in memories]
    return "\n".join(lines)


def tool_read_context(path: str) -> str:
    full = Path(settings.context_hub_path) / path
    if not full.exists():
        return f"file not found: {path}"
    return full.read_text(encoding="utf-8")


def tool_write_context(path: str, content: str, append: bool = False) -> str:
    full = Path(settings.context_hub_path) / path
    full.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if append else "w"
    with open(full, mode, encoding="utf-8") as f:
        f.write(content)
    return f"written to {path}"
