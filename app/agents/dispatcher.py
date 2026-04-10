from __future__ import annotations

from app.agents.base_agent import run_agent
from app.integrations.slack_client import SlackClient
from app.integrations.telegram_client import TelegramClient
from app.integrations.telegram_payload import extract_telegram_text
from app.integrations.whatsapp_client import WhatsAppClient
from app.integrations.whatsapp_payload import extract_whatsapp_text
from app.models.event import Event


def _agent_context(event: Event) -> dict:
    return {"event_id": str(event.id), "source": event.source}


def dispatch_whatsapp_message(event: Event) -> dict:
    from_number, text = extract_whatsapp_text(event.payload)
    output = run_agent(text or "", context=_agent_context(event))

    if from_number and output.get("reply"):
        client = WhatsAppClient()
        if client.is_configured():
            client.send_text(to=from_number, text=output["reply"])

    return {**output, "kind": "agent"}


def dispatch_telegram_message(event: Event) -> dict:
    chat_id, text = extract_telegram_text(event.payload)
    output = run_agent(text or "", context=_agent_context(event))

    if chat_id and output.get("reply"):
        client = TelegramClient()
        if client.is_configured():
            client.send_text(chat_id=chat_id, text=output["reply"])

    return {**output, "kind": "agent"}


def dispatch_slack_message(event: Event) -> dict:
    payload = event.payload
    # Slack Events API: event.event.text + event.event.channel
    slack_event = payload.get("event", {})
    text = slack_event.get("text", "")
    channel = slack_event.get("channel")

    output = run_agent(text, context=_agent_context(event))

    if channel and output.get("reply"):
        client = SlackClient()
        if client.is_configured():
            client.send_text(channel=channel, text=output["reply"])

    return {**output, "kind": "agent"}
