from datetime import timedelta
from unittest.mock import Mock, patch

import pytest
import requests
from django.utils import timezone

from bot.client import DiscordClient, DiscordError
from bot.linking import LinkError, create_link_code, get_user_by_discord_id, link_discord
from bot.models import DiscordAccount
from bot.notifications import notify_user

pytestmark = pytest.mark.django_db

LINK_CODE_URL = "/api/discord/link-code"
LINK_URL = "/api/discord/link"
DISCORD_ID = "123456789012345678"


@pytest.fixture(autouse=True)
def discord_settings(settings):
    settings.DISCORD_BOT_TOKEN = "test-token"
    settings.DISCORD_INVITE_URL = "https://discord.com/oauth2/authorize?client_id=1"


@pytest.fixture
def linked_user(user):
    account = create_link_code(user)
    link_discord(account.link_code, DISCORD_ID)
    return user


def fake_response(status_code, json_data=None):
    response = Mock(status_code=status_code, text="error")
    response.json.return_value = json_data or {}
    return response


class TestLinkCodeEndpoint:
    def test_requires_auth(self, api_client):
        assert api_client.post(LINK_CODE_URL).status_code == 401

    def test_creates_code(self, auth_client):
        response = auth_client.post(LINK_CODE_URL)

        assert response.status_code == 201
        body = response.json()
        assert len(body["code"]) == 6
        assert body["invite_url"].startswith("https://discord.com/")

    def test_new_code_replaces_old(self, auth_client, user):
        first = auth_client.post(LINK_CODE_URL).json()["code"]
        second = auth_client.post(LINK_CODE_URL).json()["code"]

        assert first != second
        assert DiscordAccount.objects.get(user=user).link_code == second


class TestLinking:
    def test_success(self, user):
        code = create_link_code(user).link_code

        linked = link_discord(code.lower(), DISCORD_ID)

        assert linked == user
        account = DiscordAccount.objects.get(user=user)
        assert account.discord_id == DISCORD_ID
        assert account.link_code is None
        assert get_user_by_discord_id(DISCORD_ID) == user

    def test_wrong_code(self, user):
        create_link_code(user)

        with pytest.raises(LinkError):
            link_discord("WRONG1", DISCORD_ID)

    def test_expired_code(self, user):
        account = create_link_code(user)
        account.code_expires_at = timezone.now() - timedelta(minutes=1)
        account.save()

        with pytest.raises(LinkError, match="прострочений"):
            link_discord(account.link_code, DISCORD_ID)

    def test_code_cannot_be_reused(self, user):
        code = create_link_code(user).link_code
        link_discord(code, DISCORD_ID)

        with pytest.raises(LinkError):
            link_discord(code, "999")

    def test_discord_already_linked_to_other_user(self, linked_user, admin):
        code = create_link_code(admin).link_code

        with pytest.raises(LinkError, match="іншого акаунта"):
            link_discord(code, DISCORD_ID)


class TestLinkStatusEndpoint:
    def test_requires_auth(self, api_client):
        assert api_client.get(LINK_URL).status_code == 401

    def test_not_linked(self, auth_client):
        response = auth_client.get(LINK_URL)

        assert response.status_code == 200
        assert response.json()["linked"] is False

    def test_linked(self, auth_client, linked_user):
        response = auth_client.get(LINK_URL)

        assert response.json()["linked"] is True
        assert response.json()["linked_at"] is not None

    def test_unlink(self, auth_client, linked_user):
        response = auth_client.delete(LINK_URL)

        assert response.status_code == 204
        assert get_user_by_discord_id(DISCORD_ID) is None

    def test_unlink_when_not_linked(self, auth_client):
        response = auth_client.delete(LINK_URL)

        assert response.status_code == 404


class TestDiscordClient:
    @patch("bot.client.requests.post")
    def test_send_dm(self, mock_post):
        mock_post.side_effect = [
            fake_response(200, {"id": "555"}),
            fake_response(200, {"id": "777"}),
        ]

        DiscordClient().send_dm(DISCORD_ID, "Привіт")

        dm_call, message_call = mock_post.call_args_list
        assert dm_call.args[0].endswith("/users/@me/channels")
        assert dm_call.kwargs["json"] == {"recipient_id": DISCORD_ID}
        assert dm_call.kwargs["headers"]["Authorization"] == "Bot test-token"
        assert message_call.args[0].endswith("/channels/555/messages")
        assert message_call.kwargs["json"] == {"content": "Привіт"}

    @patch("bot.client.requests.post")
    def test_api_error(self, mock_post):
        mock_post.return_value = fake_response(403)

        with pytest.raises(DiscordError):
            DiscordClient().send_dm(DISCORD_ID, "Привіт")

    @patch("bot.client.requests.post")
    def test_network_error(self, mock_post):
        mock_post.side_effect = requests.ConnectionError("no internet")

        with pytest.raises(DiscordError):
            DiscordClient().send_dm(DISCORD_ID, "Привіт")

    def test_missing_token(self, settings):
        settings.DISCORD_BOT_TOKEN = ""

        with pytest.raises(DiscordError):
            DiscordClient()


class TestNotifyUser:
    @patch("bot.notifications.DiscordClient")
    def test_sends_to_linked_user(self, mock_client, linked_user):
        assert notify_user(linked_user, "Замовлення відправлено") is True
        mock_client.return_value.send_dm.assert_called_once_with(
            DISCORD_ID, "Замовлення відправлено"
        )

    @patch("bot.notifications.DiscordClient")
    def test_skips_unlinked_user(self, mock_client, user):
        assert notify_user(user, "Текст") is False
        mock_client.assert_not_called()

    @patch("bot.notifications.DiscordClient")
    def test_discord_error_does_not_raise(self, mock_client, linked_user):
        mock_client.return_value.send_dm.side_effect = DiscordError("down")

        assert notify_user(linked_user, "Текст") is False
