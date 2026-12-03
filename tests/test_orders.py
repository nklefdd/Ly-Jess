from decimal import Decimal

import pytest

from cart.models import Cart
from catalog.models import Category, Product
from orders.models import Order

URL = "/api/orders"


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


def test_delivery_requires_city_and_branch(auth_client, order_cart):
    response = auth_client.post(URL, payload(delivery_method="nova_poshta"), format="json")
    assert response.status_code == 400
    assert set(response.json()["error"]["details"]) == {"city", "np_branch"}
    response = auth_client.post(
        URL, payload(delivery_method="nova_poshta", city="Київ", np_branch="12"), format="json"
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
