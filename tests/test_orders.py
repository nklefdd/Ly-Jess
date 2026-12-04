from decimal import Decimal
from importlib import import_module
from types import SimpleNamespace
from uuid import uuid4

import pytest
from django.apps import apps
from django.db import connection

from cart.models import Cart
from catalog.models import Category, Product
from orders.models import Order
from orders.nova_poshta import city_selection

URL = "/api/orders"
KYIV_ID = "8d5a980d-391c-11dd-90d9-001a92567626"


def payload(**changes):
    return {
        "full_name": "Олена Коваленко",
        "phone": "050 123 45 67",
        "delivery_method": "pickup",
        **changes,
    }


@pytest.fixture
def order_product(db):
    category = Category.objects.create(name="Коти", slug="cats")
    return Product.objects.create(
        category=category, sku="cats-01",
        size="2 kg", images=["img/product.webp"], name="Корм", price=Decimal("19.95"), stock=5
    )


@pytest.fixture
def order_cart(user, order_product):
    cart = Cart.objects.create(user=user)
    cart.items.create(product=order_product, quantity=2)
    return cart


@pytest.fixture
def order_id(auth_client, order_cart):
    response = auth_client.post(URL, payload(), format="json")
    assert response.status_code == 201
    return response.json()["id"]


@pytest.mark.parametrize("method,path", [
    ("get", URL), ("post", URL), ("get", f"{URL}/1"), ("patch", f"{URL}/1/status"),
])
def test_orders_require_authentication(method, path, api_client):
    assert getattr(api_client, method)(path).status_code == 401


def test_checkout_records_snapshot_and_clears_cart(
    auth_client, order_cart, order_product, settings
):
    settings.IMAGE_BASE_URL = "https://images.example.test"
    response = auth_client.post(URL, payload(city="ignored"), format="json")

    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "new"
    assert 100_000_000 <= data["number"] <= 999_999_999
    assert data["phone"] == "+380501234567"
    assert data["city"] == ""
    assert data["total"] == "39.90"
    assert data["items"] == [
        {"product": order_product.pk, "name": "Корм", "price": "19.95", "quantity": 2,
         "image": "https://images.example.test/img/product.webp", "size": "2 kg"}
    ]
    assert not order_cart.items.exists()
    order_product.refresh_from_db()
    assert order_product.stock == 3

    Product.objects.filter(pk=order_product.pk).update(name="Новий корм", price=20)
    assert auth_client.get(f'{URL}/{data["id"]}').json()["items"] == data["items"]
    assert auth_client.post(URL, payload(), format="json").status_code == 400
    assert Order.objects.count() == 1


def test_checkout_retries_an_order_number_collision(
    auth_client, order_cart, order_product, monkeypatch
):
    created = auth_client.post(URL, payload(), format="json")
    assert created.status_code == 201
    existing_number = created.json()["number"]
    next_number = 100_000_001 if existing_number != 100_000_001 else 100_000_002
    numbers = iter([existing_number, next_number])
    monkeypatch.setattr("orders.services.generate_order_number", lambda: next(numbers))
    order_cart.items.create(product=order_product, quantity=1)

    result = auth_client.post(URL, payload(), format="json")

    assert result.status_code == 201
    assert result.json()["number"] == next_number
    assert auth_client.get(f'{URL}/{result.json()["id"]}').json()["number"] == next_number


def test_delivery_requires_city_and_branch(auth_client, order_cart):
    response = auth_client.post(URL, payload(delivery_method="nova_poshta"), format="json")
    assert response.status_code == 400
    assert set(response.json()["error"]["details"]) == {"city", "np_branch"}
    manual = payload(delivery_method="nova_poshta", city="Київ", np_branch="12")
    response = auth_client.post(URL, manual, format="json")
    assert response.status_code == 400
    assert set(response.json()["error"]["details"]) == {"city"}
    manual["city_selection"] = city_selection(KYIV_ID, "Інший населений пункт")
    response = auth_client.post(URL, manual, format="json")
    assert response.status_code == 400
    assert set(response.json()["error"]["details"]) == {"city"}
    manual["city_selection"] = city_selection(KYIV_ID, "Київ")
    response = auth_client.post(
        URL, manual, format="json",
    )
    assert response.status_code == 201
    assert response.json()["np_branch"] == "12"


def test_checkout_fails_atomically_if_any_product_is_unavailable(
    auth_client, order_cart, order_product
):
    unavailable = Product.objects.create(
        category=order_product.category, sku="cats-02", name="Ласощі", price=10, stock=0
    )
    order_cart.items.create(product=unavailable, quantity=1)
    assert auth_client.post(URL, payload(), format="json").status_code == 409
    order_product.refresh_from_db()
    assert order_product.stock == 5
    assert order_cart.items.count() == 2
    assert not Order.objects.exists()


def test_status_access_and_transitions(auth_client, admin_client, order_id):
    status_url = f"{URL}/{order_id}/status"

    assert auth_client.patch(status_url, {"status": "confirmed"}, format="json").status_code == 403
    assert admin_client.patch(status_url, {"status": "shipped"}, format="json").status_code == 409
    for target in ["confirmed", "shipped", "delivered"]:
        response = admin_client.patch(status_url, {"status": target}, format="json")
        assert response.status_code == 200
        assert response.json()["status"] == target
    assert auth_client.patch(status_url, {"status": "cancelled"}, format="json").status_code == 409


def test_cancel_returns_stock_only_once(auth_client, admin_client, order_id, order_product):
    status_url = f"{URL}/{order_id}/status"
    assert admin_client.patch(status_url, {"status": "confirmed"}, format="json").status_code == 200

    for _ in range(2):
        response = auth_client.patch(status_url, {"status": "cancelled"}, format="json")
        assert response.status_code == 200
        assert response.json()["status"] == "cancelled"
        order_product.refresh_from_db()
        assert order_product.stock == 5


def test_buyer_only_sees_own_orders(auth_client, admin_client, admin, order_id):
    order = Order.objects.get(pk=order_id)
    order.user = admin
    order.save(update_fields=["user"])

    assert auth_client.get(URL).json() == []
    assert auth_client.get(f"{URL}/{order_id}").status_code == 404
    response = auth_client.patch(f"{URL}/{order_id}/status", {"status": "cancelled"}, format="json")
    assert response.status_code == 404
    assert admin_client.get(f"{URL}/{order_id}").status_code == 200
    assert len(admin_client.get(URL, {"status": "new"}).json()) == 1
    assert admin_client.get(URL, {"status": "cancelled"}).json() == []


def test_product_in_order_cannot_be_deleted(admin_client, order_id, order_product):
    response = admin_client.delete(f"/api/products/{order_product.pk}")
    assert response.status_code == 409
    assert Product.objects.filter(pk=order_product.pk).exists()


@pytest.mark.parametrize(("initial", "accepted"), [
    ("new", {"confirmed", "cancelled"}),
    ("confirmed", {"shipped", "cancelled"}),
    ("shipped", {"delivered"}),
    ("delivered", set()),
    ("cancelled", set()),
])
@pytest.mark.parametrize("target", ["new", "confirmed", "shipped", "delivered", "cancelled"])
def test_order_transition_preserves_or_restores_stock(
    initial, accepted, target, admin_client, order_id, order_product
):
    Order.objects.filter(pk=order_id).update(status=initial)
    starting_stock = 5 if initial == "cancelled" else 3
    Product.objects.filter(pk=order_product.pk).update(stock=starting_stock)
    allowed = target == initial or target in accepted

    response = admin_client.patch(f"{URL}/{order_id}/status", {"status": target}, format="json")

    assert response.status_code == (200 if allowed else 409)
    assert Order.objects.get(pk=order_id).status == (target if allowed else initial)
    order_product.refresh_from_db()
    restores = allowed and initial != "cancelled" and target == "cancelled"
    assert order_product.stock == starting_stock + (2 if restores else 0)


@pytest.mark.parametrize(("stock", "active", "expected"), [
    (0, True, 409),
    (1, True, 409),
    (2, True, 201),
    (3, True, 201),
    (0, False, 409),
    (2, False, 409),
])
def test_checkout_rechecks_inventory_after_item_is_in_cart(
    stock, active, expected, auth_client, order_cart, order_product
):
    Product.objects.filter(pk=order_product.pk).update(stock=stock, is_active=active)

    response = auth_client.post(URL, payload(), format="json")

    assert response.status_code == expected
    order_product.refresh_from_db()
    if expected == 201:
        assert order_product.stock == stock - 2
        assert not order_cart.items.exists()
        assert Order.objects.filter(pk=response.json()["id"]).exists()
    else:
        assert order_product.stock == stock
        assert order_cart.items.get().quantity == 2
        assert not Order.objects.exists()


@pytest.mark.parametrize(("price", "quantity", "other_price", "other_quantity", "total"), [
    ("0.01", 3, "0.02", 7, "0.17"),
    ("0.10", 2, "0.10", 1, "0.30"),
    ("1.99", 3, "2.67", 2, "11.31"),
    ("499.95", 2, "79.90", 3, "1239.60"),
    ("99999999.99", 4, "0.01", 4, "400000000.00"),
])
def test_checkout_totals_keep_exact_cents(
    price, quantity, other_price, other_quantity, total, auth_client, order_cart, order_product
):
    Product.objects.filter(pk=order_product.pk).update(price=Decimal(price))
    order_cart.items.filter(product=order_product).update(quantity=quantity)
    other = Product.objects.create(
        category=order_product.category, sku="other", name="Ласощі",
        price=Decimal(other_price), stock=other_quantity,
    )
    order_cart.items.create(product=other, quantity=other_quantity)

    response = auth_client.post(URL, payload(), format="json")

    assert response.status_code == 201
    data = response.json()
    assert data["total"] == total
    assert [(item["price"], item["quantity"]) for item in data["items"]] == [
        (price, quantity), (other_price, other_quantity),
    ]


@pytest.mark.parametrize(("city", "branch", "missing"), [
    ("", "21", {"city"}),
    ("Київ", "", {"np_branch"}),
    ("   ", "\t", {"city", "np_branch"}),
])
def test_invalid_delivery_details_leave_cart_unchanged(
    city, branch, missing, auth_client, order_cart, order_product
):
    response = auth_client.post(
        URL, payload(delivery_method="nova_poshta", city=city, np_branch=branch,
                     city_selection=city_selection(KYIV_ID, "Київ") if city.strip() else ""),
        format="json",
    )
    assert response.status_code == 400
    assert set(response.json()["error"]["details"]) == missing
    assert order_cart.items.get().quantity == 2
    order_product.refresh_from_db()
    assert order_product.stock == 5
    assert not Order.objects.exists()


def test_checkout_keeps_cart_when_no_order_number_can_be_reserved(
    auth_client, order_cart, order_product, monkeypatch
):
    first = auth_client.post(URL, payload(), format="json")
    assert first.status_code == 201
    number = first.json()["number"]
    monkeypatch.setattr("orders.services.generate_order_number", lambda: number)
    order_cart.items.create(product=order_product, quantity=1)

    response = auth_client.post(URL, payload(), format="json")

    assert response.status_code == 409
    assert Order.objects.count() == 1
    assert order_cart.items.get().quantity == 1
    order_product.refresh_from_db()
    assert order_product.stock == 3


def test_unavailable_payment_method_preserves_cart(auth_client, order_cart, order_product):
    response = auth_client.post(URL, payload(payment_method="online"), format="json")
    assert response.status_code == 400
    assert set(response.json()["error"]["details"]) == {"payment_method"}
    assert order_cart.items.get().quantity == 2
    assert not Order.objects.exists()
    order_product.refresh_from_db()
    assert order_product.stock == 5


def test_retired_payment_migration_restores_reservation_once(
    auth_client, order_cart, order_product,
):
    response = auth_client.post(URL, payload(), format="json")
    assert response.status_code == 201
    pending = Order.objects.get(pk=response.json()["id"])
    pending.payment_status = Order.Payment.PENDING
    pending.payment_reference = uuid4()
    pending.save(update_fields=["payment_status", "payment_reference"])
    order_cart.items.create(product=order_product, quantity=1)

    migration = import_module("orders.migrations.0005_release_unpaid_orders")
    editor = SimpleNamespace(connection=connection)
    migration.release_unpaid_orders(apps, editor)
    migration.release_unpaid_orders(apps, editor)

    pending.refresh_from_db()
    order_product.refresh_from_db()
    assert pending.status == Order.Status.CANCELLED
    assert pending.payment_status == Order.Payment.FAILED
    assert pending.payment_reference is not None
    assert order_product.stock == 5
    assert order_cart.items.get().quantity == 3
