from __future__ import annotations

import httpx

from app.config import settings


class SlackClient:
    def __init__(self) -> None:
        self._bot_token = settings.slack_bot_token

    def is_configured(self) -> bool:
        return bool(self._bot_token)

    def send_text(self, *, channel: str, text: str) -> dict:
        if not self.is_configured():
            raise RuntimeError("Slack client not configured")
        with httpx.Client(timeout=20) as client:
            resp = client.post(
                "https://slack.com/api/chat.postMessage",
                json={"channel": channel, "text": text},
                headers={"Authorization": f"Bearer {self._bot_token}"},
            )
            resp.raise_for_status()
            return resp.json()

    def notify_deploy(self, message: str) -> None:
        if not settings.slack_deploy_webhook:
            return
        with httpx.Client(timeout=10) as client:
            client.post(settings.slack_deploy_webhook, json={"text": message})
