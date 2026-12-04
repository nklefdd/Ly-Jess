from decimal import Decimal

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from accounts.models import User
from catalog.models import Category, Product
from orders.models import Order


@pytest.fixture
def stocked_catalog(db):
    category = Category.objects.create(name="Коти", slug="cats")
    return [
        Product.objects.create(
            category=category, sku=f"cats-{n}", name=f"Корм {n}", price=Decimal("50"), stock=10,
        )
        for n in range(3)
    ]


def test_seed_demo_creates_roles_and_orders(stocked_catalog):
    call_command("seed_demo")

    roles = {user.username: user.role for user in User.objects.all()}
    assert roles == {"demo_admin": "admin", "demo_manager": "manager", "demo_buyer": "user"}
    statuses = sorted(Order.objects.values_list("status", flat=True))
    assert statuses == ["delivered", "new", "shipped"]
    assert User.objects.get(username="demo_buyer").check_password("LyJess-Demo-2026")


def test_seed_demo_is_idempotent(stocked_catalog):
    call_command("seed_demo")
    call_command("seed_demo", password="Another-Pass-77")

    assert User.objects.count() == 3
    assert Order.objects.count() == 3
    assert User.objects.get(username="demo_manager").check_password("Another-Pass-77")


def test_seed_demo_requires_catalog(db):
    with pytest.raises(CommandError):
        call_command("seed_demo")

    assert not User.objects.exists()
