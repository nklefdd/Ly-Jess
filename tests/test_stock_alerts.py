from datetime import timedelta

import pytest
from django.utils import timezone

from bot.models import DiscordAccount, StockAlert
from bot.stock_alerts import deliver_stock_alerts
from catalog.models import Category, Product


@pytest.fixture
def unavailable_product(db):
    category = Category.objects.create(name="Коти", slug="cats")
    return Product.objects.create(
        sku="stock-alert", name="Корм для котів", category=category, price="99.00",
    )


def test_subscribe_unsubscribe_and_keep_alerts_private(
    unavailable_product, api_client, auth_client, admin_client, user,
):
    url = f"/api/products/{unavailable_product.pk}/stock-alert"
    assert api_client.get(url).status_code == 401
    assert auth_client.post(url).status_code == 409
    DiscordAccount.objects.create(user=user, discord_id="123456789")
    assert auth_client.post(url).status_code == 201
    assert auth_client.post(url).status_code == 200
    assert auth_client.get(url).json() == {"subscribed": True, "linked": True}
    assert admin_client.get(url).json()["subscribed"] is False
    assert admin_client.delete(url).status_code == 204
    assert StockAlert.objects.filter(user=user, product=unavailable_product).count() == 1
    assert auth_client.delete(url).status_code == 204
    assert not StockAlert.objects.exists()


def test_worker_waits_for_active_stock_retries_failures_and_sends_once(
    unavailable_product, auth_client, user, monkeypatch,
):
    product = unavailable_product
    DiscordAccount.objects.create(user=user, discord_id="123456789")
    url = f"/api/products/{product.pk}/stock-alert"
    assert auth_client.post(url).status_code == 201
    seen = []

    def notify(buyer, message):
        seen.append((buyer, message))
        return len(seen) == 2

    monkeypatch.setattr("bot.stock_alerts.notify_user", notify)
    deliver_stock_alerts()
    Product.objects.filter(pk=product.pk).update(stock=2, is_active=False)
    deliver_stock_alerts()
    assert not seen

    Product.objects.filter(pk=product.pk).update(is_active=True)
    assert auth_client.post(url).status_code == 409
    deliver_stock_alerts()
    deliver_stock_alerts()
    assert len(seen) == 1
    alert = StockAlert.objects.get()
    assert alert.last_attempt_at is not None

    StockAlert.objects.update(last_attempt_at=timezone.now() - timedelta(minutes=6))
    deliver_stock_alerts()
    deliver_stock_alerts()
    assert len(seen) == 2
    assert seen[1][0] == user
    assert product.name in seen[1][1]
    assert not StockAlert.objects.exists()
