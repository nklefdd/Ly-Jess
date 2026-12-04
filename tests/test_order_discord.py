from unittest.mock import patch

import pytest
from django.db import transaction

from orders.models import Order


@pytest.fixture
def buyer_order(user):
    return Order.objects.create(
        user=user, full_name="Олена Коваленко", phone="+380501234567",
        delivery_method=Order.Delivery.PICKUP, total="15.00",
    )


def test_status_api_sends_discord_after_commit(
    buyer_order, user, admin_client, django_capture_on_commit_callbacks
):
    url = f"/api/orders/{buyer_order.pk}/status"
    with patch("bot.notifications.notify_user") as send:
        with django_capture_on_commit_callbacks(execute=True):
            response = admin_client.patch(url, {"status": "confirmed"}, format="json")
            assert response.status_code == 200
            send.assert_not_called()

        send.assert_called_once_with(user, f"Замовлення №{buyer_order.number}: підтверджене")


def test_create_and_non_status_edits_do_not_send_discord(
    user, django_capture_on_commit_callbacks
):
    with patch("bot.notifications.notify_user") as send:
        with django_capture_on_commit_callbacks(execute=True):
            order = Order.objects.create(
                user=user, full_name="Олена", phone="+380501234567",
                delivery_method=Order.Delivery.PICKUP, total="15.00",
            )
            order.comment = "Самовивіз"
            order.save(update_fields=["comment"])
            order.save(update_fields=["status"])
        send.assert_not_called()


def test_rollback_does_not_notify(buyer_order, django_capture_on_commit_callbacks):
    with patch("bot.notifications.notify_user") as send:
        with django_capture_on_commit_callbacks(execute=True):
            with pytest.raises(RuntimeError), transaction.atomic():
                buyer_order.status = Order.Status.CONFIRMED
                buyer_order.save(update_fields=["status"])
                raise RuntimeError("Відкат")
        send.assert_not_called()
    buyer_order.refresh_from_db()
    assert buyer_order.status == Order.Status.NEW


def test_discord_failure_does_not_undo_status(
    buyer_order, admin_client, django_capture_on_commit_callbacks
):
    url = f"/api/orders/{buyer_order.pk}/status"
    with patch("bot.notifications.notify_user", side_effect=RuntimeError("Discord is offline")):
        with django_capture_on_commit_callbacks(execute=True):
            response = admin_client.patch(url, {"status": "confirmed"}, format="json")
    assert response.status_code == 200
    buyer_order.refresh_from_db()
    assert buyer_order.status == Order.Status.CONFIRMED
