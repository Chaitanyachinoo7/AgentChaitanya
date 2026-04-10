from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import db_session
from app.models.event import Event
from app.webhooks.base import safe_json_loads, verify_hmac_sha256
from app.worker import celery_app

router = APIRouter()


@router.post("")
async def inbound_webhook(request: Request) -> JSONResponse:
    raw_body = await request.body()

    # Slack URL verification challenge
    payload = safe_json_loads(raw_body)
    if payload.get("type") == "url_verification":
        return JSONResponse({"challenge": payload.get("challenge")})

    if settings.slack_signing_secret:
        timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
        sig_basestring = f"v0:{timestamp}:".encode() + raw_body
        signature = request.headers.get("X-Slack-Signature")
        if not verify_hmac_sha256(
            secret=settings.slack_signing_secret,
            body=sig_basestring,
            signature_header=signature,
        ):
            raise HTTPException(status_code=401, detail="invalid Slack signature")

    headers = dict(request.headers)

    with db_session() as session:
        event = Event(source="slack", signature_valid=True, headers=headers, payload=payload)
        session.add(event)
        session.flush()
        event_id = str(event.id)

    celery_app.send_task("process_event", args=[event_id])
    return JSONResponse({"ok": True, "event_id": event_id})
