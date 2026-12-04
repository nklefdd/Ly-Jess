import json
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from catalog.models import Category, Product


@pytest.fixture(autouse=True)
def local_photos(settings):
    settings.IMAGE_BASE_URL = ""


@pytest.fixture
def dogs(db):
    return Category.objects.create(name="Собаки", slug="dogs")


@pytest.fixture
def cats(db):
    return Category.objects.create(name="Коти", slug="cats")


def make_product(category, sku, **fields):
    defaults = {
        "name": f"Товар {sku}",
        "brand": "Brit",
        "size": "1 кг",
        "price": Decimal("100"),
        "stock": 10,
        "animal": Product.Animal.DOG,
    }
    defaults.update(fields)
    return Product.objects.create(category=category, sku=sku, **defaults)


@pytest.fixture
def catalog(dogs, cats):
    return [
        make_product(dogs, "dogs-01", name="Royal Canin Mini Adult", brand="Royal Canin",
                     price=Decimal("899"), images=["img/products/dogs-01.jpg"]),
        make_product(dogs, "dogs-02", name="Корм Природа для собак", brand="Природа",
                     price=Decimal("49"), stock=0),
        make_product(cats, "cats-01", name="Whiskas з куркою", brand="Whiskas",
                     price=Decimal("79"), animal=Product.Animal.CAT),
        make_product(cats, "cats-02", name="Прихований товар", is_active=False),
    ]


def product_payload(**fields):
    payload = {
        "sku": "dogs-99",
        "category": "dogs",
        "name": "Brit Premium Adult M",
        "brand": "Brit",
        "size": "3 кг",
        "price": "499.00",
        "stock": 5,
        "animal": "dog",
        "images": ["img/products/dogs-99-1.jpg", "img/products/dogs-99-2.jpg"],
    }
    payload.update(fields)
    return payload


def names(response):
    return [item["name"] for item in response.json()["results"]]


def test_categories_are_public_and_count_active_products(api_client, catalog):
    response = api_client.get("/api/categories")

    assert response.status_code == 200
    counts = {c["slug"]: c["products_count"] for c in response.json()}
    assert counts == {"dogs": 2, "cats": 1}


def test_admin_creates_category(admin_client, db):
    response = admin_client.post("/api/categories", {"name": "Риби", "slug": "fish"})

    assert response.status_code == 201
    assert Category.objects.filter(slug="fish").exists()


def test_category_with_duplicate_slug_is_rejected(admin_client, dogs):
    response = admin_client.post("/api/categories", {"name": "Пси", "slug": "dogs"})

    assert response.status_code == 400
    assert "slug" in response.json()["error"]["details"]


def test_create_category_without_token_returns_401(api_client, db):
    response = api_client.post("/api/categories", {"name": "Риби", "slug": "fish"})

    assert response.status_code == 401


def test_create_category_as_user_returns_403(auth_client, db):
    response = auth_client.post("/api/categories", {"name": "Риби", "slug": "fish"})

    assert response.status_code == 403


def test_category_with_products_cannot_be_deleted(admin_client, catalog, dogs):
    response = admin_client.delete(f"/api/categories/{dogs.pk}")

    assert response.status_code == 409
    assert Category.objects.filter(pk=dogs.pk).exists()


def test_empty_category_is_deleted(admin_client, db):
    category = Category.objects.create(name="Риби", slug="fish")

    response = admin_client.delete(f"/api/categories/{category.pk}")

    assert response.status_code == 204
    assert not Category.objects.filter(pk=category.pk).exists()


def test_brand_directory_counts_active_products_and_groups_case_variants(api_client, catalog, dogs):
    make_product(dogs, "dogs-03", brand="royal canin")
    make_product(dogs, "dogs-04", brand="", name="Royal Canin comparison")

    response = api_client.get("/api/brands")
    assert response.status_code == 200
    brands = response.json()
    assert [(brand["name"], brand["products_count"]) for brand in brands] == [
        ("Royal Canin", 2), ("Whiskas", 1), ("Природа", 1),
    ]
    assert brands[0]["image"] == brands[0]["image_path"] == "img/brands/royal-canin.webp"

    response = api_client.get("/api/products", {"brand": "Royal Canin"})
    assert response.status_code == 200
    assert response.json()["count"] == 2


def test_product_list_is_public_and_paginated(api_client, catalog):
    response = api_client.get("/api/products")

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 3
    assert {"next", "previous", "results"} <= body.keys()


def test_guest_does_not_see_inactive_products(api_client, catalog):
    response = api_client.get("/api/products")

    assert "Прихований товар" not in names(response)


def test_admin_sees_inactive_products(admin_client, catalog):
    response = admin_client.get("/api/products")

    assert response.json()["count"] == 4


def test_product_contains_cover_image(api_client, catalog):
    response = api_client.get(f"/api/products/{catalog[0].pk}")

    body = response.json()
    assert body["image"] == "img/products/dogs-01.jpg"
    assert body["category"] == "dogs"
    assert body["category_name"] == "Собаки"


def test_photos_get_cloud_url_when_base_is_set(api_client, catalog, settings):
    settings.IMAGE_BASE_URL = "https://pub-test.r2.dev/"

    body = api_client.get(f"/api/products/{catalog[0].pk}").json()

    assert body["image"] == "https://pub-test.r2.dev/img/products/dogs-01.jpg"
    assert body["images"] == ["https://pub-test.r2.dev/img/products/dogs-01.jpg"]


def test_cloud_url_is_used_in_product_list(api_client, catalog, settings):
    settings.IMAGE_BASE_URL = "https://pub-test.r2.dev"

    results = api_client.get("/api/products?search=royal").json()["results"]

    assert results[0]["image"] == "https://pub-test.r2.dev/img/products/dogs-01.jpg"


def test_absolute_photo_url_is_not_changed(admin_client, dogs, settings):
    settings.IMAGE_BASE_URL = "https://pub-test.r2.dev"
    payload = product_payload(images=["https://example.com/photo.jpg"])

    response = admin_client.post("/api/products", payload, format="json")

    assert response.status_code == 201
    assert response.json()["image"] == "https://example.com/photo.jpg"
    assert Product.objects.get(sku="dogs-99").images == ["https://example.com/photo.jpg"]


def test_product_without_photos_has_no_image_with_cloud_base(api_client, catalog, settings):
    settings.IMAGE_BASE_URL = "https://pub-test.r2.dev"

    body = api_client.get(f"/api/products/{catalog[1].pk}").json()

    assert body["image"] is None
    assert body["images"] == []


def test_photos_stay_relative_without_base(api_client, catalog, settings):
    settings.IMAGE_BASE_URL = ""

    body = api_client.get(f"/api/products/{catalog[0].pk}").json()

    assert body["image"] == "img/products/dogs-01.jpg"


def test_filter_by_category(api_client, catalog):
    response = api_client.get("/api/products", {"category": "cats"})

    assert names(response) == ["Whiskas з куркою"]


def test_filter_by_animal(api_client, catalog):
    response = api_client.get("/api/products", {"animal": "cat"})

    assert names(response) == ["Whiskas з куркою"]


def test_unknown_animal_returns_400(api_client, catalog):
    response = api_client.get("/api/products", {"animal": "dragon"})

    assert response.status_code == 400
    assert "animal" in response.json()["error"]["details"]


def test_filter_by_brand_ignores_case(api_client, catalog):
    response = api_client.get("/api/products", {"brand": "royal canin"})

    assert names(response) == ["Royal Canin Mini Adult"]


def test_filter_by_price_range(api_client, catalog):
    response = api_client.get("/api/products", {"min_price": "50", "max_price": "100"})

    assert names(response) == ["Whiskas з куркою"]


def test_invalid_price_filter_returns_400(api_client, catalog):
    response = api_client.get("/api/products", {"min_price": "дешево"})

    assert response.status_code == 400
    assert "min_price" in response.json()["error"]["details"]


@pytest.mark.parametrize("field,value", [
    ("min_price", "NaN"),
    ("max_price", "Infinity"),
    ("max_price", "-Infinity"),
])
def test_nonfinite_price_filter_returns_400(api_client, catalog, field, value):
    response = api_client.get("/api/products", {field: value})

    assert response.status_code == 400
    assert field in response.json()["error"]["details"]


def test_negative_price_filter_returns_400(api_client, catalog):
    response = api_client.get("/api/products", {"max_price": "-5"})

    assert response.status_code == 400


def test_filter_in_stock(api_client, catalog):
    response = api_client.get("/api/products", {"in_stock": "true"})

    assert "Корм Природа для собак" not in names(response)
    assert len(names(response)) == 2


def test_search_is_case_insensitive_for_cyrillic(api_client, catalog):
    response = api_client.get("/api/products", {"search": "ПРИРОДА"})

    assert names(response) == ["Корм Природа для собак"]


def test_search_by_latin_name(api_client, catalog):
    response = api_client.get("/api/products", {"search": "mini"})

    assert names(response) == ["Royal Canin Mini Adult"]


def test_ordering_by_price(api_client, catalog):
    response = api_client.get("/api/products", {"ordering": "-price"})

    assert names(response) == [
        "Royal Canin Mini Adult", "Whiskas з куркою", "Корм Природа для собак",
    ]


def test_invalid_ordering_returns_400(api_client, catalog):
    response = api_client.get("/api/products", {"ordering": "stock"})

    assert response.status_code == 400


def test_page_size_param(api_client, catalog):
    response = api_client.get("/api/products", {"page_size": 2})

    body = response.json()
    assert len(body["results"]) == 2
    assert body["next"] is not None


def test_page_out_of_range_returns_404(api_client, catalog):
    response = api_client.get("/api/products", {"page": 99})

    assert response.status_code == 404


def test_product_detail(api_client, catalog):
    response = api_client.get(f"/api/products/{catalog[0].pk}")

    assert response.status_code == 200
    assert response.json()["sku"] == "dogs-01"


def test_inactive_product_is_hidden_from_guest(api_client, catalog):
    response = api_client.get(f"/api/products/{catalog[3].pk}")

    assert response.status_code == 404


def test_missing_product_returns_404(api_client, db):
    response = api_client.get("/api/products/9999")

    assert response.status_code == 404
    assert response.json()["error"]["status"] == 404


def test_admin_creates_product(admin_client, dogs):
    response = admin_client.post("/api/products", product_payload(), format="json")

    assert response.status_code == 201
    body = response.json()
    assert body["image"] == "img/products/dogs-99-1.jpg"
    assert Product.objects.get(sku="dogs-99").search_text.startswith("brit premium")


def test_create_product_without_token_returns_401(api_client, dogs):
    response = api_client.post("/api/products", product_payload(), format="json")

    assert response.status_code == 401


def test_create_product_as_user_returns_403(auth_client, dogs):
    response = auth_client.post("/api/products", product_payload(), format="json")

    assert response.status_code == 403
    assert not Product.objects.filter(sku="dogs-99").exists()


@pytest.mark.parametrize("price", ["0", "-10"])
def test_product_price_must_be_positive(admin_client, dogs, price):
    response = admin_client.post("/api/products", product_payload(price=price), format="json")

    assert response.status_code == 400
    assert "price" in response.json()["error"]["details"]


def test_product_stock_cannot_be_negative(admin_client, dogs):
    response = admin_client.post("/api/products", product_payload(stock=-1), format="json")

    assert response.status_code == 400
    assert "stock" in response.json()["error"]["details"]


def test_product_with_unknown_category_is_rejected(admin_client, dogs):
    response = admin_client.post(
        "/api/products", product_payload(category="fish"), format="json"
    )

    assert response.status_code == 400
    assert "category" in response.json()["error"]["details"]


def test_duplicate_sku_is_rejected(admin_client, catalog):
    response = admin_client.post(
        "/api/products", product_payload(sku="dogs-01"), format="json"
    )

    assert response.status_code == 400
    assert "sku" in response.json()["error"]["details"]


def test_admin_updates_product(admin_client, catalog):
    product = catalog[0]
    payload = product_payload(sku=product.sku, price="799.00")

    response = admin_client.put(f"/api/products/{product.pk}", payload, format="json")

    assert response.status_code == 200
    product.refresh_from_db()
    assert product.price == Decimal("799.00")


def test_user_cannot_update_product(auth_client, catalog):
    product = catalog[0]

    response = auth_client.put(
        f"/api/products/{product.pk}", product_payload(sku=product.sku), format="json"
    )

    assert response.status_code == 403


def test_admin_deletes_product(admin_client, catalog):
    response = admin_client.delete(f"/api/products/{catalog[0].pk}")

    assert response.status_code == 204
    assert not Product.objects.filter(pk=catalog[0].pk).exists()


def test_user_cannot_delete_product(auth_client, catalog):
    response = auth_client.delete(f"/api/products/{catalog[0].pk}")

    assert response.status_code == 403


@pytest.fixture
def products_file(tmp_path):
    data = {
        "categories": [{"slug": "dogs", "name": "Собаки"}, {"slug": "gear", "name": "Амуніція"}],
        "products": [
            {"category": "dogs", "name": "Brit Premium Adult M", "brand": "Brit",
             "size": "3 кг", "price": 499, "description": "Сухий корм.",
             "image": "img/products/dogs-01.jpg"},
            {"category": "dogs", "name": "Brit Premium Adult L", "brand": "Brit",
             "size": "3 кг", "price": 489, "description": "Сухий корм.",
             "image": "img/products/dogs-02-1.jpg",
             "images": ["img/products/dogs-02-1.jpg", "img/products/dogs-02-2.jpg"]},
            {"category": "gear", "name": "Kong Classic", "brand": "Kong",
             "size": "1 шт", "price": 449, "description": "Іграшка.", "image": None},
        ],
    }
    path = tmp_path / "products.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


def test_seed_creates_categories_and_products(db, products_file):
    call_command("seed_products", file=str(products_file))

    assert Category.objects.count() == 2
    assert Product.objects.count() == 3
    first = Product.objects.get(sku="dogs-01")
    assert first.images == ["img/products/dogs-01.jpg"]
    assert first.animal == Product.Animal.DOG
    assert Product.objects.get(sku="dogs-02").images == [
        "img/products/dogs-02-1.jpg", "img/products/dogs-02-2.jpg",
    ]
    kong = Product.objects.get(sku="gear-01")
    assert kong.images == []
    assert kong.animal == Product.Animal.OTHER


def test_seed_twice_updates_instead_of_duplicating(db, products_file):
    call_command("seed_products", file=str(products_file))
    data = json.loads(products_file.read_text(encoding="utf-8"))
    data["products"][0]["price"] = 555
    products_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    call_command("seed_products", file=str(products_file))

    assert Product.objects.count() == 3
    assert Product.objects.get(sku="dogs-01").price == Decimal("555")


def test_seed_with_missing_file_fails(db, tmp_path):
    with pytest.raises(CommandError):
        call_command("seed_products", file=str(tmp_path / "nope.json"))


def test_seed_with_unknown_category_fails_without_changes(db, tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({
        "categories": [{"slug": "dogs", "name": "Собаки"}],
        "products": [{"category": "fish", "name": "Корм", "price": 10}],
    }), encoding="utf-8")

    with pytest.raises(CommandError):
        call_command("seed_products", file=str(path))

    assert not Category.objects.exists()


def test_seed_explicit_stock_preserves_existing_inventory_unless_reset(db, products_file):
    data = json.loads(products_file.read_text(encoding="utf-8"))
    data["products"][0].update(sku="demo-dog", stock=112)
    products_file.write_text(json.dumps(data), encoding="utf-8")
    call_command("seed_products", file=str(products_file))

    product = Product.objects.get(sku="demo-dog")
    assert product.stock == 112
    Product.objects.filter(pk=product.pk).update(stock=49)
    call_command("seed_products", file=str(products_file))
    product.refresh_from_db()
    assert product.stock == 49

    call_command("seed_products", file=str(products_file), reset_stock=True)
    product.refresh_from_db()
    assert product.stock == 112
