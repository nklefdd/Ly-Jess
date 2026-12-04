import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest
from django.contrib.auth import get_user_model

from bot.models import DiscordAccount
from catalog.models import Category, Product
from orders.models import Order, OrderItem

expect = pytest.importorskip("playwright.sync_api").expect
pytestmark = pytest.mark.browser
FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
PHONE = "0501234567"
PASSWORD = "Willow-Forest-539!"
NEW_PASSWORD = "Clover-River-849!"


@pytest.fixture(scope="session", autouse=True)
def allow_django_orm_in_playwright_tests():
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("DJANGO_ALLOW_ASYNC_UNSAFE", "true")
        yield


class QuietStaticHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


@pytest.fixture(scope="session")
def storefront_origin():
    handler = partial(QuietStaticHandler, directory=str(FRONTEND))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


@pytest.fixture
def storefront(page, live_server, storefront_origin, settings):
    settings.CORS_ALLOWED_ORIGINS = [storefront_origin]
    settings.DISCORD_BOT_TOKEN = ""
    settings.IMAGE_BASE_URL = ""
    api_url = f"{live_server.url}/api"
    page.add_init_script(script=f"""
      const liveFetch = window.fetch.bind(window);
      window.fetch = (url, options) => liveFetch(typeof url === "string"
        ? url.replace("http://127.0.0.1:8000/api", {json.dumps(api_url)}) : url, options);
    """)
    allowed_origins = (f"{storefront_origin}/", f"{live_server.url}/")
    page.route("**/*", lambda route: route.continue_()
               if route.request.url.startswith(allowed_origins) else route.abort())
    page.set_default_timeout(8000)
    return storefront_origin


@pytest.fixture
def store_products(transactional_db):
    category = Category.objects.create(name="Собаки", slug="dogs")
    products = [
        ("Royal Canin Mini Adult", "Royal Canin", "royal-01", "100.00", 5),
        ("Royal Canin Mini Starter", "Royal Canin", "royal-02", "120.00", 4),
        ("Brit Premium Adult", "Brit", "brit-01", "60.00", 3),
    ]
    return [
        Product.objects.create(
            name=name, brand=brand, sku=sku, price=price, stock=stock,
            category=category, animal="dog", images=["img/brand-logo-orange.png"],
        )
        for name, brand, sku, price, stock in products
    ]


@pytest.fixture
def buyer(transactional_db):
    return get_user_model().objects.create_user(
        username="browser-buyer", first_name="Олена", last_name="Коваль",
        phone="+380501234567", password=PASSWORD,
    )


def sign_in(page, storefront, password=PASSWORD):
    page.goto(f"{storefront}/login.html")
    form = page.locator("#login-form")
    form.locator("[name=phone]").fill(PHONE)
    form.locator("[name=password]").fill(password)
    form.locator("[type=submit]").click()
    expect(page).to_have_url(f"{storefront}/profile.html")
    expect(page.locator("[data-user-name]")).to_have_text("Олена Коваль")


def add_to_cart(page, storefront, product):
    page.goto(f"{storefront}/product.html?id={product.pk}")
    page.locator("[data-product-purchase] [data-purchase-action=add]").click()
    expect(page.locator("[data-cart-summary] a")).to_be_visible()


def test_order_thumbnails_start_in_the_same_column(page, storefront, buyer, store_products):
    for count, total in enumerate(["95.00", "18094.38", "8396.00", "94530.00"], start=1):
        order = Order.objects.create(
            user=buyer, full_name="Олена Коваль", phone=buyer.phone, delivery_method="pickup",
            total=total,
        )
        for position in range(count):
            product = store_products[position % len(store_products)]
            OrderItem.objects.create(
                order=order, product=product, name=product.name, price=product.price, quantity=1,
            )

    sign_in(page, storefront)
    previews = page.locator(".order-preview")
    expect(previews).to_have_count(4)
    expect(page.locator(".order-preview-more")).to_have_text("+1")
    for width in (1280, 390, 320):
        page.set_viewport_size({"width": width, "height": 850})
        positions = [
            preview.locator(".purchase-thumb").first.bounding_box()["x"]
            for preview in previews.all()
        ]
        assert max(positions) - min(positions) < 1
        assert page.locator(".order-header").evaluate_all(
            "(rows) => rows.every(row => row.scrollWidth <= row.clientWidth)"
        )


def test_buyer_journey_from_registration_to_cancellation(page, storefront, store_products):
    product = store_products[0]
    page.goto(f"{storefront}/register.html")
    form = page.locator("#register-form")
    form.locator("[name=first_name]").fill("Олена")
    form.locator("[name=phone]").fill(PHONE)
    form.locator("[name=password]").fill(PASSWORD)
    form.locator("[name=password_confirmation]").fill(PASSWORD)
    form.locator("[type=checkbox]").check()
    form.locator("[type=submit]").click()
    expect(page).to_have_url(f"{storefront}/profile.html")
    expect(page.locator("[data-user-name]")).to_have_text("Олена")

    page.goto(f"{storefront}/brands.html")
    page.locator("[data-brand-search]").fill("Royal Canin")
    page.locator("[data-brand-directory] a").click()
    expect(page.locator("[data-grid] .shop-card")).to_have_count(2)
    page.locator("[data-grid] .shop-card").filter(has_text=product.name).click()
    favorite = page.locator("[data-product-purchase] [data-purchase-action=favorite]")
    favorite.click()
    expect(favorite).to_have_attribute("aria-pressed", "true")

    page.locator("[data-product-purchase] [data-purchase-action=add]").click()
    page.locator("[data-cart-summary] a").click()
    checkout = page.locator("[data-checkout-form]")
    expect(checkout.locator("[name=full_name]")).to_have_value("Олена")
    checkout.locator("[type=submit]").click()

    order = page.locator(".order-details")
    expect(order).to_have_count(1)
    expect(order.locator(".order-heading")).to_contain_text("Замовлення №")
    actual = Order.objects.get()
    expect(order.locator(".order-heading")).to_contain_text(str(actual.number))
    expect(page.locator("[data-panel-tab=orders] p.success")).to_be_visible()
    expect(page.locator(".order-confirmation")).to_contain_text("Дякуємо за замовлення")
    expect(page.locator(".order-confetti > span")).to_have_count(28)
    product.refresh_from_db()
    assert product.stock == 4

    page.reload()
    expect(order.locator("summary")).to_be_visible()
    expect(order.locator(".order-expanded")).not_to_be_visible()
    expect(page.locator("[data-panel-tab=orders] p.success")).to_have_count(0)
    order.locator("summary").click()
    order.locator("[data-purchase-action=cancel]").click()
    dialog = page.locator("[data-order-cancel]")
    expect(dialog.locator("h2")).to_contain_text(str(actual.number))
    dialog.locator("[data-keep-order]").click()
    expect(dialog).not_to_be_visible()
    expect(order.locator(".order-status")).to_have_text("Нове")

    order.locator("[data-purchase-action=cancel]").click()
    dialog.locator("[type=submit]").click()
    expect(order.locator(".order-status")).to_have_text("Скасовано")
    product.refresh_from_db()
    assert product.stock == 5


@pytest.mark.parametrize("action", ["increase", "edit", "remove", "clear"])
def test_checkout_controls_stay_consistent_after_cart_change(
    action, page, storefront, buyer, store_products
):
    sign_in(page, storefront)
    add_to_cart(page, storefront, store_products[0])
    page.locator("[data-cart-summary] a").click()
    submit = page.locator("[data-checkout-form] [type=submit]")
    expect(submit).to_be_enabled()
    page.locator(".header-actions [data-panel-open=cart]").click()
    drawer = page.locator("[data-panel=cart]")
    if action == "increase":
        drawer.locator('[data-quantity-step="1"]').click()
    elif action == "edit":
        quantity = drawer.locator("[data-cart-quantity]")
        quantity.fill("3")
        quantity.press("Tab")
    elif action == "remove":
        drawer.locator('[data-purchase-action="remove"]').click()
    else:
        drawer.locator('[data-purchase-action="clear"]').click()

    if action in {"remove", "clear"}:
        expect(page.locator("[data-checkout-items] .purchase-product-row")).to_have_count(0)
        expect(submit).to_be_disabled()
    else:
        expected = "2 ×" if action == "increase" else "3 ×"
        expect(page.locator("[data-checkout-items] .purchase-item-meta")).to_contain_text(expected)
        expect(submit).to_be_enabled()


@pytest.mark.parametrize("failure", [429, 500, 503, "network"])
def test_temporary_profile_failure_keeps_session_and_allows_retry(
    failure, page, storefront, buyer
):
    sign_in(page, storefront)
    api_pattern = "**/api/auth/me"

    def temporarily_fail(route):
        if route.request.method == "OPTIONS":
            route.continue_()
        elif failure == "network":
            route.abort()
        else:
            route.fulfill(status=failure, json={"error": {"message": "Temporary failure"}},
                          headers={"access-control-allow-origin": storefront})

    page.route(api_pattern, temporarily_fail)
    page.reload()
    expect(page.locator("[data-profile-error]")).to_be_visible()
    assert page.evaluate("Boolean(sessionStorage.getItem('access'))")
    assert page.evaluate("Boolean(sessionStorage.getItem('refresh'))")
    expect(page).to_have_url(f"{storefront}/profile.html")
    page.unroute(api_pattern, temporarily_fail)
    page.locator("[data-profile-retry]").click()
    expect(page.locator("[data-user-name]")).to_have_text("Олена Коваль")
    expect(page.locator("[data-profile-error]")).not_to_be_visible()


def test_password_change_prompts_login_with_new_password(page, storefront, buyer):
    sign_in(page, storefront)
    page.locator("[data-tab=security]").click()
    form = page.locator("#password-form")
    form.locator("[name=old_password]").fill(PASSWORD)
    form.locator("[name=new_password]").fill(NEW_PASSWORD)
    form.locator("[name=new_password_confirmation]").fill(NEW_PASSWORD)
    form.locator("[type=submit]").click()
    expect(page.locator("[data-password-changed]")).to_be_visible()
    expect(page).to_have_url(f"{storefront}/login.html")
    assert page.evaluate("!sessionStorage.getItem('access') && !sessionStorage.getItem('refresh')")
    sign_in(page, storefront, NEW_PASSWORD)
    expect(page.locator("[data-user-name]")).to_have_text("Олена Коваль")


def test_temporary_token_refresh_failure_allows_retry(page, storefront, buyer):
    sign_in(page, storefront)
    refresh_url = "**/api/auth/refresh"
    page.evaluate("sessionStorage.setItem('access', 'invalid-access-token')")

    def temporarily_fail(route):
        if route.request.method == "OPTIONS":
            route.continue_()
            return
        route.fulfill(status=503, json={}, headers={"access-control-allow-origin": storefront})

    page.route(refresh_url, temporarily_fail)
    page.reload()
    expect(page.locator("[data-profile-error]")).to_be_visible()
    assert page.evaluate("Boolean(sessionStorage.getItem('refresh'))")

    page.unroute(refresh_url, temporarily_fail)
    page.locator("[data-profile-retry]").click()
    expect(page.locator("[data-user-name]")).to_have_text("Олена Коваль")
    assert page.evaluate("sessionStorage.getItem('access') !== 'invalid-access-token'")


def test_rejected_tokens_redirect_to_login_and_clear_session(page, storefront, buyer):
    sign_in(page, storefront)
    page.evaluate("""() => {
      sessionStorage.setItem('access', 'invalid-access-token');
      sessionStorage.setItem('refresh', 'invalid-refresh-token');
    }""")
    page.reload()
    expect(page).to_have_url(f"{storefront}/login.html")
    assert page.evaluate("!sessionStorage.getItem('access') && !sessionStorage.getItem('refresh')")


def test_brand_filter_survives_sort_and_can_be_cleared(page, storefront, store_products):
    page.goto(f"{storefront}/brands.html")
    page.locator("[data-brand-search]").fill("Royal Canin")
    page.locator("[data-brand-directory] a").click()
    cards = page.locator("[data-grid] .shop-card h3")
    expect(cards).to_have_text(["Royal Canin Mini Adult", "Royal Canin Mini Starter"])
    page.locator("[data-sort]").select_option("-price")
    expect(cards).to_have_text(["Royal Canin Mini Starter", "Royal Canin Mini Adult"])
    assert "brand=Royal+Canin" in page.url and "ordering=-price" in page.url
    page.locator("[data-clear-brand]").click()
    expect(cards).to_have_text(
        ["Royal Canin Mini Starter", "Royal Canin Mini Adult", "Brit Premium Adult"]
    )
    assert "brand=" not in page.url


@pytest.mark.parametrize("width", [320, 390, 900, 1440])
def test_homepage_and_catalog_fit_the_viewport(width, page, storefront, store_products):
    page.set_viewport_size({"width": width, "height": 850})
    page.goto(f"{storefront}/index.html")
    expect(page.locator(".home-category")).to_have_count(1)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator(".home-category").click()
    expect(page.locator("[data-grid] .shop-card")).to_have_count(3)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_catalog_filters_combine_with_brand_and_survive_reload(page, storefront, store_products):
    Product.objects.filter(pk=store_products[1].pk).update(stock=0)
    page.goto(f"{storefront}/catalog.html?brand=Royal+Canin")
    filters = page.locator("[data-catalog-filters]")
    cards = page.locator("[data-grid] .shop-card h3")
    expect(cards).to_have_count(2)
    filters.locator("[name=in_stock]").check()
    filters.locator("[name=min_price]").fill("80")
    filters.locator("[name=max_price]").fill("130")
    filters.locator("[type=submit]").click()
    expect(cards).to_have_text(["Royal Canin Mini Adult"])
    page.reload()
    expect(cards).to_have_text(["Royal Canin Mini Adult"])
    expect(filters.locator("[name=in_stock]")).to_be_checked()
    filters.locator("[name=max_price]").fill("70")
    filters.locator("[type=submit]").click()
    expect(filters.locator("[data-filter-error]")).to_be_visible()
    filters.locator("[type=reset]").click()
    expect(cards).to_have_count(2)


def test_recent_products_exclude_current_and_follow_visit_order(page, storefront, store_products):
    for product in store_products:
        page.goto(f"{storefront}/product.html?id={product.pk}")
        expect(page.locator("[data-name]")).to_have_text(product.name)
    recent = page.locator("[data-product-recent] .shop-card h3")
    expect(recent).to_have_text([store_products[1].name, store_products[0].name])
    page.reload()
    expect(recent).to_have_text([store_products[1].name, store_products[0].name])


def test_stock_alert_can_be_toggled_from_product_page(page, storefront, buyer, store_products):
    product = store_products[0]
    Product.objects.filter(pk=product.pk).update(stock=0)
    DiscordAccount.objects.create(user=buyer, discord_id="123456789")
    sign_in(page, storefront)
    page.goto(f"{storefront}/product.html?id={product.pk}")
    toggle = page.locator("[data-stock-toggle]")
    expect(toggle).to_have_text("Сповістити, коли з’явиться")
    toggle.click()
    expect(toggle).to_have_text("Скасувати сповіщення")
    page.reload()
    expect(toggle).to_have_text("Скасувати сповіщення")
    toggle.click()
    expect(toggle).to_have_text("Сповістити, коли з’явиться")


@pytest.mark.parametrize("kind", ["branch", "locker"])
def test_checkout_selects_branch_or_locker(
    kind, page, storefront, buyer, store_products, monkeypatch,
):
    if kind == "locker":
        page.set_viewport_size({"width": 390, "height": 850})
    city_id = "8d5a980d-391c-11dd-90d9-001a92567626"
    point = "Поштомат №67" if kind == "locker" else "Відділення №67"
    point += ": вул. Данькевича, 16"

    def lookup(method, **properties):
        assert properties["CityRef"] == city_id
        return [{
            "Ref": "point-67", "Description": point, "Latitude": "50.52", "Longitude": "30.61",
            "CategoryOfWarehouse": "Postomat" if kind == "locker" else "Branch",
        }]

    def city_page(method, **properties):
        assert method == "getCities"
        assert properties["FindByString"] == "К"
        if properties["Page"] == "1":
            return [{"Ref": "8d5a980d-391c-11dd-90d9-001a92567625",
                     "Description": "Канів", "AreaDescription": "Черкаська"}], 31
        return [{"Ref": city_id, "Description": "Київ", "AreaDescription": "Київська"}], 31

    def locker_page(method, **properties):
        assert method == "getWarehouses"
        assert properties["CityRef"] == city_id
        assert properties["map_points"] is True
        if properties["Page"] == "1":
            return [
                {"id": "first", "name": "Поштомат №100", "coordinates": [50.50, 30.57]},
                {"id": "last", "name": "Поштомат №200", "coordinates": [50.55, 30.65]},
            ], 1001
        return [{"id": "point-67", "name": point, "coordinates": [50.52, 30.61]}], 1001

    monkeypatch.setattr("orders.views.directory_page", city_page)
    monkeypatch.setattr("orders.nova_poshta.directory_lookup", lookup)
    monkeypatch.setattr("orders.nova_poshta.directory_page", locker_page)
    sign_in(page, storefront)
    add_to_cart(page, storefront, store_products[0])
    page.locator("[data-cart-summary] a").click()
    form = page.locator("[data-checkout-form]")
    form.locator("[name=delivery_method]").select_option("nova_poshta")
    form.locator(f"[name=nova_poshta_kind][value={kind}]").check()
    city = form.locator("[name=city]")
    city.fill("К")
    expect(form.locator("[name=np_branch]")).to_be_disabled()
    assert not city.evaluate("(field) => field.checkValidity()")
    expect(form.get_by_role("button", name="Канів Черкаська")).to_be_visible()
    form.locator(".delivery-suggestion-more").click()
    form.get_by_role("button", name="Київ Київська").click()
    if kind == "locker":
        expect(form.locator("[name=np_branch]")).to_have_value("")
        expect(form.locator("[data-map-canvas]")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        form.get_by_title(point, exact=True).click()
        expect(form.locator(".checkout-locker-marker.is-selected")).to_have_count(1)
        form.locator("[data-point-map-toggle]").click()
        form.locator("[data-point-map-toggle]").click()
        expect(form.locator(".checkout-locker-marker.is-selected")).to_have_count(1)
    else:
        expect(form.locator("[data-point-map-toggle]")).not_to_be_visible()
        form.locator("[name=np_branch]").fill("67")
        form.locator("[data-branch-suggestions] button").click()
    expect(form.locator("[name=np_branch]")).to_have_value(point)
    expect(form.locator("[data-selected-point]")).to_contain_text(point)
    form.locator("[type=submit]").click()
    expect(page.locator(".order-details")).to_have_count(1)
    label = "Поштомат" if kind == "locker" else "Відділення"
    expect(page.locator(".order-delivery dt")).to_have_text(["Місто", label])
    order = Order.objects.get()
    assert order.city == "Київ"
    assert order.np_branch == point
