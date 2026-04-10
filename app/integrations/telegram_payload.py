from __future__ import annotations


def extract_telegram_text(payload: dict) -> tuple[int | str | None, str | None]:
    if not payload:
        return None, None
    message = payload.get("message") or payload.get("edited_message")
    if not isinstance(message, dict):
        return None, None
    chat = message.get("chat")
    chat_id = chat.get("id") if isinstance(chat, dict) else None
    text = message.get("text") or message.get("caption")
    return chat_id, text
