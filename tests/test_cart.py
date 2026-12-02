from decimal import Decimal

import pytest

from cart.models import Cart, CartItem
from catalog.models import Category, Product

CART_URL = "/api/cart"
ITEMS_URL = "/api/cart/items"


@pytest.fixture
def cart_product(db):
    category = Category.objects.create(name="Собаки", slug="dogs")
    return Product.objects.create(
        sku="dogs-01", category=category, name="Корм", price=Decimal("19.95"), stock=5
    )


@pytest.mark.parametrize("method,url", [
    ("get", CART_URL),
    ("post", ITEMS_URL),
    ("patch", f"{ITEMS_URL}/1"),
    ("delete", f"{ITEMS_URL}/1"),
    ("delete", CART_URL),
])
def test_cart_requires_authentication(api_client, method, url):
    assert getattr(api_client, method)(url).status_code == 401


def test_empty_cart(auth_client, user):
    response = auth_client.get(CART_URL)
    assert response.json() == {"items": [], "total": "0.00"}
    assert not Cart.objects.filter(user=user).exists()


def test_add_merge_update_and_remove(auth_client, cart_product):
    payload = {"product": cart_product.pk, "quantity": 2}
    created = auth_client.post(ITEMS_URL, payload, format="json")
    repeated = auth_client.post(ITEMS_URL, payload, format="json")

    assert created.status_code == repeated.status_code == 201
    assert created.json()["id"] == repeated.json()["id"]
    assert repeated.json()["quantity"] == 4
    url = f'{ITEMS_URL}/{created.json()["id"]}'

    response = auth_client.patch(url, {"quantity": 3}, format="json")
    assert response.status_code == 204
    cart = auth_client.get(CART_URL).json()
    assert cart["total"] == "59.85"
    assert cart["items"][0]["subtotal"] == "59.85"
    assert cart["items"][0]["product"]["id"] == cart_product.pk
    cart_product.refresh_from_db()
    assert cart_product.stock == 5

    assert auth_client.delete(url).status_code == 204
    assert auth_client.get(CART_URL).json()["items"] == []


def test_clear_only_own_cart(auth_client, user, admin, cart_product):
    own = Cart.objects.create(user=user)
    other = Cart.objects.create(user=admin)
    CartItem.objects.create(cart=own, product=cart_product, quantity=1)
    other_item = CartItem.objects.create(cart=other, product=cart_product, quantity=1)

    assert auth_client.delete(CART_URL).status_code == 204
    assert auth_client.delete(CART_URL).status_code == 204
    assert not own.items.exists()
    assert CartItem.objects.filter(pk=other_item.pk).exists()


def test_other_cart_item_returns_404_even_for_admin(admin_client, user, cart_product):
    cart = Cart.objects.create(user=user)
    item = CartItem.objects.create(cart=cart, product=cart_product, quantity=1)
    url = f"{ITEMS_URL}/{item.pk}"

    assert admin_client.get(CART_URL).json()["items"] == []
    assert admin_client.patch(url, {"quantity": 2}, format="json").status_code == 404
    assert admin_client.delete(url).status_code == 404
    assert cart.items.get().quantity == 1


@pytest.mark.parametrize("quantity", [0, -1, 6])
def test_rejects_invalid_quantity(auth_client, cart_product, user, quantity):
    response = auth_client.post(
        ITEMS_URL, {"product": cart_product.pk, "quantity": quantity}, format="json"
    )
    assert response.status_code == 400
    assert "quantity" in response.json()["error"]["details"]
    assert not Cart.objects.filter(user=user).exists()


def test_rejects_cumulative_and_edited_quantity_above_stock(auth_client, cart_product):
    payload = {"product": cart_product.pk, "quantity": 3}
    created = auth_client.post(ITEMS_URL, payload, format="json")
    pk = created.json()["id"]
    repeated = auth_client.post(ITEMS_URL, payload, format="json")
    patch = auth_client.patch(f"{ITEMS_URL}/{pk}", {"quantity": 6}, format="json")

    assert repeated.status_code == patch.status_code == 400
    assert CartItem.objects.get(pk=pk).quantity == 3


@pytest.mark.parametrize("stock,is_active", [(0, True), (5, False)])
def test_rejects_unavailable_product(auth_client, cart_product, stock, is_active):
    Product.objects.filter(pk=cart_product.pk).update(stock=stock, is_active=is_active)
    response = auth_client.post(
        ITEMS_URL, {"product": cart_product.pk, "quantity": 1}, format="json"
    )
    assert response.status_code == 400
    assert "product" in response.json()["error"]["details"]


def test_nonexistent_product_returns_validation_error(auth_client):
    response = auth_client.post(ITEMS_URL, {"product": 99999, "quantity": 1}, format="json")
    assert response.status_code == 400
    assert "product" in response.json()["error"]["details"]
