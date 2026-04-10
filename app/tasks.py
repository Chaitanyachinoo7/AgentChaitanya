from __future__ import annotations

import uuid
from datetime import datetime, timezone

import sentry_sdk

from app.config import settings
from app.database import db_session
from app.models.event import Event, EventStatus
from app.models.result import Result
from app.worker import celery_app

if settings.sentry_dsn:
    sentry_sdk.init(dsn=settings.sentry_dsn)


@celery_app.task(name="process_event", bind=True, max_retries=3)
def process_event(self, event_id: str) -> dict:
    try:
        event_uuid = uuid.UUID(event_id)
    except Exception:
        return {"ok": False, "error": "invalid event_id"}

    with db_session() as session:
        event = session.get(Event, event_uuid)
        if not event:
            return {"ok": False, "error": "event not found"}
        event.status = EventStatus.processing
        session.flush()

    try:
        output = _route_event(event_uuid)
        with db_session() as session:
            event = session.get(Event, event_uuid)
            if event:
                event.status = EventStatus.completed
                event.processed_at = datetime.now(timezone.utc)
                session.add(
                    Result(event_id=event_uuid, kind=output.get("kind", "unknown"), output=output)
                )
        return {"ok": True, "event_id": event_id, "output": output}

    except Exception as exc:
        sentry_sdk.capture_exception(exc)
        with db_session() as session:
            event = session.get(Event, event_uuid)
            if event:
                event.status = EventStatus.failed
                event.processed_at = datetime.now(timezone.utc)
                event.error = str(exc)
        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)


def _route_event(event_id: uuid.UUID) -> dict:
    with db_session() as session:
        event = session.get(Event, event_id)
        if not event:
            raise RuntimeError("event not found")

        source = event.source

    from app.agents.dispatcher import (
        dispatch_slack_message,
        dispatch_telegram_message,
        dispatch_whatsapp_message,
    )

    handlers = {
        "whatsapp": dispatch_whatsapp_message,
        "telegram": dispatch_telegram_message,
        "slack": dispatch_slack_message,
    }

    with db_session() as session:
        event = session.get(Event, event_id)
        handler = handlers.get(source)
        if handler and event:
            return handler(event)

    return {"kind": "noop", "message": f"no handler for source: {source}"}


@celery_app.task(name="run_workflow")
def run_workflow(workflow_name: str, initial_data: dict | None = None) -> dict:
    from app.workflows.engine import run_workflow as _run

    try:
        output = _run(workflow_name, initial_data or {})
        return {"ok": True, "workflow": workflow_name, "output": output}
    except Exception as exc:
        sentry_sdk.capture_exception(exc)
        return {"ok": False, "workflow": workflow_name, "error": str(exc)}
