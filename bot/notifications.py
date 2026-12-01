import logging

from .client import DiscordClient, DiscordError
from .models import DiscordAccount

logger = logging.getLogger(__name__)


def notify_user(user, text):
    """Надсилає користувачу повідомлення в Discord, якщо акаунт прив'язаний.

    Помилка Discord не повинна ламати основну дію (наприклад, зміну статусу
    замовлення), тому вона лише логується.
    """
    account = DiscordAccount.objects.filter(user=user, discord_id__isnull=False).first()
    if account is None:
        return False
    try:
        DiscordClient().send_dm(account.discord_id, text)
    except DiscordError as exc:
        logger.warning("Не вдалося надіслати повідомлення user_id=%s: %s", user.pk, exc)
        return False
    return True
