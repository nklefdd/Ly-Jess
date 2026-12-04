from datetime import timedelta

from discord.utils import escape_markdown, escape_mentions
from django.db.models import Exists, F, OuterRef, Q
from django.utils import timezone

from .models import DiscordAccount, StockAlert
from .notifications import notify_user


def deliver_stock_alerts():
    now = timezone.now()
    retry_before = now - timedelta(minutes=5)
    linked_accounts = DiscordAccount.objects.filter(
        user_id=OuterRef("user_id"), discord_id__isnull=False,
    )
    ready = StockAlert.objects.filter(
        Q(last_attempt_at__isnull=True) | Q(last_attempt_at__lte=retry_before),
        Exists(linked_accounts),
        product__is_active=True,
        product__stock__gt=0,
    )
    alerts = list(ready.select_related("user", "product").order_by(
        F("last_attempt_at").asc(nulls_first=True), "pk",
    )[:25])
    for alert in alerts:
        if not ready.filter(pk=alert.pk).update(last_attempt_at=now):
            continue
        product_name = escape_mentions(escape_markdown(str(alert.product)))
        if notify_user(alert.user, f"Знову в наявності в Ly-Jess: **{product_name}**"):
            alert.delete()
