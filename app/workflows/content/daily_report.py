from __future__ import annotations

from app.workflows.engine import Node, register_workflow


def _collect(_: dict) -> dict:
    return {"items": ["system healthy", "agent loop active"]}


def _summarize(data: dict) -> dict:
    items = data.get("items", [])
    return {"summary": " | ".join(items) if items else "no items"}


def _notify(data: dict) -> dict:
    summary = data.get("summary", "")
    try:
        from app.integrations.slack_client import SlackClient
        client = SlackClient()
        if client.is_configured() and summary:
            client.notify_deploy(f"Daily report: {summary}")
    except Exception:
        pass
    return {"notified": True}


nodes = [
    Node(name="collect", fn=_collect),
    Node(name="summarize", fn=_summarize, deps=("collect",)),
    Node(name="notify", fn=_notify, deps=("summarize",)),
]

register_workflow("content.daily_report", nodes)
