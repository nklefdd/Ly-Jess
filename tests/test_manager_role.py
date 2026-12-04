from decimal import Decimal

import pytest

from accounts.models import User
from cart.models import Cart
from catalog.models import Category, Product
from orders.models import Order

from .conftest import PASSWORD, client_for

PRODUCTS_URL = "/api/products"
ORDERS_URL = "/api/orders"


@pytest.fixture
def manager(db):
    return User.objects.create_user(
        username="manager", phone="+380500000003", password=PASSWORD, is_manager=True,
    )


@pytest.fixture
def manager_client(manager):
    return client_for(manager)


@pytest.fixture
def product(db):
    category = Category.objects.create(name="Собаки", slug="dogs")
    return Product.objects.create(
        category=category, sku="dogs-01", name="Корм", price=Decimal("100"), stock=5,
    )


@pytest.fixture
def hidden_product(product):
    return Product.objects.create(
        category=product.category, sku="dogs-02", name="Прихований", price=Decimal("50"),
        is_active=False,
    )


@pytest.fixture
def order_id(auth_client, user, product):
    Cart.objects.create(user=user).items.create(product=product, quantity=1)
    response = auth_client.post(ORDERS_URL, {
        "full_name": "Олена Коваленко", "phone": "0501234567", "delivery_method": "pickup",
    }, format="json")
    assert response.status_code == 201
    return response.json()["id"]


def test_profile_shows_manager_role(manager_client):
    response = manager_client.get("/api/auth/me")

    assert response.status_code == 200
    assert response.json()["role"] == "manager"


def test_manager_updates_stock_and_price(manager_client, product):
    response = manager_client.patch(
        f"{PRODUCTS_URL}/{product.pk}", {"stock": 40, "price": "120.00"}, format="json"
    )

    assert response.status_code == 200
    product.refresh_from_db()
    assert product.stock == 40
    assert product.price == Decimal("120.00")


def test_manager_sees_inactive_products(manager_client, hidden_product):
    response = manager_client.get(f"{PRODUCTS_URL}/{hidden_product.pk}")

    assert response.status_code == 200


def test_manager_cannot_delete_product(manager_client, product):
    response = manager_client.delete(f"{PRODUCTS_URL}/{product.pk}")

    assert response.status_code == 403
    assert Product.objects.filter(pk=product.pk).exists()


def test_user_cannot_update_product(auth_client, product):
    response = auth_client.patch(f"{PRODUCTS_URL}/{product.pk}", {"stock": 0}, format="json")

    assert response.status_code == 403


def test_guest_cannot_update_product(api_client, product):
    response = api_client.patch(f"{PRODUCTS_URL}/{product.pk}", {"stock": 0}, format="json")

    assert response.status_code == 401


def test_manager_cannot_manage_categories(manager_client, db):
    response = manager_client.post("/api/categories", {"name": "Риби", "slug": "fish"})

    assert response.status_code == 403


def test_manager_cannot_manage_users(manager_client, user):
    assert manager_client.get("/api/users").status_code == 403
    response = manager_client.patch(f"/api/users/{user.pk}", {"role": "admin"}, format="json")
    assert response.status_code == 403


def test_manager_sees_all_orders_and_moves_status(manager_client, order_id):
    assert [order["id"] for order in manager_client.get(ORDERS_URL).json()] == [order_id]

    response = manager_client.patch(
        f"{ORDERS_URL}/{order_id}/status", {"status": "confirmed"}, format="json"
    )

    assert response.status_code == 200
    assert Order.objects.get(pk=order_id).status == Order.Status.CONFIRMED


def test_manager_cannot_skip_order_status(manager_client, order_id):
    response = manager_client.patch(
        f"{ORDERS_URL}/{order_id}/status", {"status": "delivered"}, format="json"
    )

    assert response.status_code == 409


def test_admin_assigns_and_removes_manager_role(admin_client, user):
    url = f"/api/users/{user.pk}"

    response = admin_client.patch(url, {"role": "manager"}, format="json")
    assert response.status_code == 200
    assert response.json()["role"] == "manager"
    user.refresh_from_db()
    assert user.is_manager and not user.is_staff

    response = admin_client.patch(url, {"role": "user"}, format="json")
    assert response.json()["role"] == "user"
    user.refresh_from_db()
    assert not user.is_manager


def test_admin_cannot_demote_self_to_manager(admin_client, admin):
    response = admin_client.patch(f"/api/users/{admin.pk}", {"role": "manager"}, format="json")

    assert response.status_code == 400
    admin.refresh_from_db()
    assert admin.is_staff
