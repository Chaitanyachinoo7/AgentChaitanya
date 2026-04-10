from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from app.database import db_session
from app.models.memory import Memory

MemoryKind = Literal["fact", "solution", "instruction"]


def save_memory(
    title: str,
    content: str,
    kind: MemoryKind = "fact",
    agent_id: str = "agent0",
    metadata: dict | None = None,
) -> str:
    with db_session() as session:
        mem = Memory(
            agent_id=agent_id,
            kind=kind,
            title=title,
            content=content,
            metadata_=metadata or {},
        )
        session.add(mem)
        session.flush()
        return str(mem.id)


def recall_memories(
    agent_id: str = "agent0",
    kind: MemoryKind | None = None,
    limit: int = 10,
) -> list[dict]:
    with db_session() as session:
        q = session.query(Memory).filter(Memory.agent_id == agent_id)
        if kind:
            q = q.filter(Memory.kind == kind)
        rows = q.order_by(Memory.last_used_at.desc()).limit(limit).all()

        results = []
        for row in rows:
            # bump last_used_at
            row.last_used_at = datetime.now(timezone.utc)
            results.append({
                "id": str(row.id),
                "kind": row.kind,
                "title": row.title,
                "content": row.content,
            })
        return results


def forget_memory(memory_id: str) -> bool:
    with db_session() as session:
        mem = session.query(Memory).filter(Memory.id == memory_id).first()
        if mem:
            session.delete(mem)
            return True
        return False
