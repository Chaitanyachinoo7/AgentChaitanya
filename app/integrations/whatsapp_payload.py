from __future__ import annotations


def extract_whatsapp_text(payload: dict) -> tuple[str | None, str | None]:
    try:
        for entry in payload.get("entry") or []:
            for change in entry.get("changes") or []:
                value = change.get("value") or {}
                for msg in value.get("messages") or []:
                    from_number = msg.get("from")
                    text = (msg.get("text") or {}).get("body")
                    if from_number and text:
                        return from_number, text
    except Exception:
        pass
    return None, None
