from __future__ import annotations

import redis as redis_lib

from app.config import settings
from app.database import engine
from app.workflows.engine import Node, register_workflow


def _check_db(_: dict) -> dict:
    try:
        with engine.connect() as conn:
            conn.execute(engine.dialect.statement_compiler(engine.dialect, None))
        return {"db": "ok"}
    except Exception as exc:
        return {"db": f"error: {exc}"}


def _check_redis(_: dict) -> dict:
    try:
        r = redis_lib.from_url(settings.redis_url)
        r.ping()
        return {"redis": "ok"}
    except Exception as exc:
        return {"redis": f"error: {exc}"}


def _aggregate(data: dict) -> dict:
    healthy = all(v == "ok" for v in [data.get("db"), data.get("redis")])
    return {"healthy": healthy, "services": {"db": data.get("db"), "redis": data.get("redis")}}


nodes = [
    Node(name="check_db", fn=_check_db),
    Node(name="check_redis", fn=_check_redis),
    Node(name="aggregate", fn=_aggregate, deps=("check_db", "check_redis")),
]

register_workflow("content.health_check", nodes)
