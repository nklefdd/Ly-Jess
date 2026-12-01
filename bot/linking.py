import secrets
from datetime import timedelta

from django.utils import timezone

from .models import DiscordAccount

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CODE_LENGTH = 6
CODE_TTL = timedelta(minutes=10)


class LinkError(Exception):
    pass


def _new_code():
    while True:
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
        if not DiscordAccount.objects.filter(link_code=code).exists():
            return code


def create_link_code(user):
    account, _ = DiscordAccount.objects.get_or_create(user=user)
    account.link_code = _new_code()
    account.code_expires_at = timezone.now() + CODE_TTL
    account.save(update_fields=["link_code", "code_expires_at"])
    return account


def link_discord(code, discord_id):
    """Прив'язує Discord-користувача до акаунта за одноразовим кодом."""
    code = code.strip().upper()
    discord_id = str(discord_id)
    try:
        account = DiscordAccount.objects.select_related("user").get(link_code=code)
    except DiscordAccount.DoesNotExist:
        raise LinkError("Невірний код. Згенеруйте новий у профілі на сайті.")

    if account.code_expires_at < timezone.now():
        raise LinkError("Код прострочений. Згенеруйте новий у профілі на сайті.")

    taken = DiscordAccount.objects.filter(discord_id=discord_id).exclude(pk=account.pk)
    if taken.exists():
        raise LinkError("Цей Discord уже прив'язаний до іншого акаунта.")

    account.discord_id = discord_id
    account.link_code = None
    account.code_expires_at = None
    account.linked_at = timezone.now()
    account.save()
    return account.user


def unlink_discord(user):
    updated = DiscordAccount.objects.filter(user=user, discord_id__isnull=False).update(
        discord_id=None, linked_at=None
    )
    return updated > 0


def get_user_by_discord_id(discord_id):
    account = (
        DiscordAccount.objects.select_related("user")
        .filter(discord_id=str(discord_id))
        .first()
    )
    return account.user if account else None
