import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

API_URL = "https://discord.com/api/v10"
TIMEOUT = 5


class DiscordError(Exception):
    pass


class DiscordClient:
    """Надсилає особисті повідомлення через Discord REST API."""

    def __init__(self, token=None):
        self.token = token or settings.DISCORD_BOT_TOKEN
        if not self.token:
            raise DiscordError("DISCORD_BOT_TOKEN не задано.")

    def _post(self, path, payload):
        try:
            response = requests.post(
                f"{API_URL}{path}",
                json=payload,
                headers={"Authorization": f"Bot {self.token}"},
                timeout=TIMEOUT,
            )
        except requests.RequestException as exc:
            raise DiscordError(f"Discord недоступний: {exc}") from exc

        if response.status_code >= 400:
            raise DiscordError(f"Discord повернув {response.status_code}: {response.text}")
        return response.json()

    def send_dm(self, discord_id, text):
        channel = self._post("/users/@me/channels", {"recipient_id": str(discord_id)})
        return self._post(f"/channels/{channel['id']}/messages", {"content": text})
