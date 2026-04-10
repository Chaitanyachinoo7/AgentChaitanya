from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import db_session
from app.models.event import Event
from app.webhooks.base import safe_json_loads
from app.worker import celery_app

router = APIRouter()


@router.post("")
async def inbound_webhook(request: Request) -> JSONResponse:
    raw_body = await request.body()

    if settings.telegram_webhook_secret:
        header_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
        if header_secret != settings.telegram_webhook_secret:
            raise HTTPException(status_code=401, detail="invalid webhook secret")

    payload = safe_json_loads(raw_body)
    headers = dict(request.headers)

    with db_session() as session:
        event = Event(source="telegram", signature_valid=True, headers=headers, payload=payload)
        session.add(event)
        session.flush()
        event_id = str(event.id)

    celery_app.send_task("process_event", args=[event_id])
    return JSONResponse({"ok": True, "event_id": event_id})
