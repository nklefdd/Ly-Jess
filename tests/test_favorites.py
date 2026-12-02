from decimal import Decimal

import pytest

from catalog.models import Category, Product
from favorites.models import Favorite

URL = "/api/favorites"


@pytest.fixture
def favorite_product(db):
    category = Category.objects.create(name="Коти", slug="cats")
    return Product.objects.create(
        category=category, sku="cats-01", name="Корм", price=Decimal("20.00"), stock=0
    )


@pytest.mark.parametrize("method,path", [("get", URL), ("post", URL), ("delete", f"{URL}/1")])
def test_favorites_require_authentication(api_client, method, path):
    assert getattr(api_client, method)(path).status_code == 401


def test_empty_favorites(auth_client):
    response = auth_client.get(URL)
    assert response.status_code == 200
    assert response.json() == []


def test_save_list_and_delete_favorite(auth_client, user, favorite_product):
    payload = {"product": favorite_product.pk}
    created = auth_client.post(URL, payload, format="json")
    repeated = auth_client.post(URL, payload, format="json")

    assert created.status_code == 201
    assert repeated.status_code == 200
    assert created.json() == repeated.json()
    assert created.json()["product"]["id"] == favorite_product.pk
    assert Favorite.objects.filter(user=user).count() == 1
    assert auth_client.get(URL).json() == [created.json()]

    assert auth_client.delete(f"{URL}/{favorite_product.pk}").status_code == 204
    assert auth_client.get(URL).json() == []


def test_favorites_are_private(auth_client, user, admin, favorite_product):
    other = Favorite.objects.create(user=admin, product=favorite_product)

    assert auth_client.get(URL).json() == []
    assert auth_client.delete(f"{URL}/{favorite_product.pk}").status_code == 404
    assert Favorite.objects.filter(pk=other.pk).exists()

    assert auth_client.post(URL, {"product": favorite_product.pk}, format="json").status_code == 201
    assert auth_client.delete(f"{URL}/{favorite_product.pk}").status_code == 204
    assert not Favorite.objects.filter(user=user).exists()
    assert Favorite.objects.filter(pk=other.pk).exists()


@pytest.mark.parametrize("payload", [{}, {"product": 99999}, {"product": "invalid"}])
def test_rejects_invalid_product(auth_client, payload):
    response = auth_client.post(URL, payload, format="json")
    assert response.status_code == 400
    assert "product" in response.json()["error"]["details"]


def test_cannot_save_inactive_product(auth_client, favorite_product):
    Product.objects.filter(pk=favorite_product.pk).update(is_active=False)
    response = auth_client.post(URL, {"product": favorite_product.pk}, format="json")
    assert response.status_code == 400
    assert not Favorite.objects.exists()
