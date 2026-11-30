from django.conf import settings
from django.db import models


class DiscordAccount(models.Model):
    """Зв'язок акаунта магазину з користувачем Discord."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="discord"
    )
    discord_id = models.CharField(max_length=32, unique=True, null=True, blank=True)
    link_code = models.CharField(max_length=6, unique=True, null=True, blank=True)
    code_expires_at = models.DateTimeField(null=True, blank=True)
    linked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Discord-акаунт"
        verbose_name_plural = "Discord-акаунти"

    def __str__(self):
        return f"{self.user} -> {self.discord_id or 'не прив’язано'}"

    @property
    def is_linked(self):
        return self.discord_id is not None
