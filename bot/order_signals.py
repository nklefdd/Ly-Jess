from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from . import notifications


@receiver(pre_save, sender="orders.Order", dispatch_uid="bot.track_order_status")
def track_order_status(sender, instance, raw, using, update_fields, **kwargs):
    instance._discord_previous_status = None
    saves_status = update_fields is None or "status" in update_fields
    if raw or instance._state.adding or not saves_status:
        return

    instance._discord_previous_status = (
        sender.objects.using(using).filter(pk=instance.pk).values_list("status", flat=True).first()
    )


def notify_status(user_id, text, using):
    user = get_user_model().objects.using(using).filter(pk=user_id).first()
    if user is not None:
        notifications.notify_user(user, text)


@receiver(post_save, sender="orders.Order", dispatch_uid="bot.notify_order_status")
def notify_order_status(sender, instance, created, raw, using, **kwargs):
    previous = getattr(instance, "_discord_previous_status", None)
    if raw or created or not previous or previous == instance.status or not instance.user_id:
        return

    text = f"Замовлення №{instance.number}: {instance.get_status_display().lower()}"
    user_id = instance.user_id

    def send():
        notify_status(user_id, text, using)

    transaction.on_commit(send, using=using, robust=True)
