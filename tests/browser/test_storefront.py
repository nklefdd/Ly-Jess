import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest
from django.contrib.auth import get_user_model

from catalog.models import Category, Product
from orders.models import Order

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


def add_to_cart(page, storefront, product):
    page.goto(f"{storefront}/product.html?id={product.pk}")
    page.locator("[data-product-purchase] [data-purchase-action=add]").click()
    expect(page.locator("[data-cart-summary] a")).to_be_visible()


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
