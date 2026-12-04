from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User
from cart.models import Cart
from catalog.models import Product
from orders.models import Order
from orders.services import change_status, checkout

DEFAULT_PASSWORD = "LyJess-Demo-2026"
ACCOUNTS = [
    {"username": "demo_admin", "phone": "+380500000100", "first_name": "Адмін",
     "is_staff": True, "is_superuser": True, "is_manager": False},
    {"username": "demo_manager", "phone": "+380500000101", "first_name": "Менеджер",
     "is_staff": False, "is_superuser": False, "is_manager": True},
    {"username": "demo_buyer", "phone": "+380500000102", "first_name": "Олена",
     "last_name": "Покупець", "is_staff": False, "is_superuser": False, "is_manager": False},
]
ORDER_STEPS = [0, 2, 3]


class Command(BaseCommand):
    help = "Створює демо-акаунти адміністратора, менеджера й покупця та кілька замовлень."

    def add_arguments(self, parser):
        parser.add_argument("--password", default=DEFAULT_PASSWORD)

    @transaction.atomic
    def handle(self, *args, **options):
        products = list(
            Product.objects.filter(is_active=True, stock__gte=5).order_by("id")[:len(ORDER_STEPS)]
        )
        if len(products) < len(ORDER_STEPS):
            raise CommandError("Спершу заповніть каталог: python manage.py seed_products")

        users = {}
        for fields in ACCOUNTS:
            data = dict(fields)
            username = data.pop("username")
            user, _ = User.objects.update_or_create(username=username, defaults=data)
            user.set_password(options["password"])
            user.save()
            users[username] = user

        buyer, admin = users["demo_buyer"], users["demo_admin"]
        created = 0
        if not Order.objects.filter(user=buyer).exists():
            cart, _ = Cart.objects.get_or_create(user=buyer)
            for product, steps in zip(products, ORDER_STEPS):
                cart.items.all().delete()
                cart.items.create(product=product, quantity=1)
                order = checkout(buyer, {
                    "full_name": "Олена Покупець", "phone": buyer.phone,
                    "delivery_method": Order.Delivery.PICKUP,
                })
                for _ in range(steps):
                    change_status(admin, order.pk)
                created += 1

        self.stdout.write(self.style.SUCCESS(
            f"Демо-акаунти готові (пароль: {options['password']}). Нових замовлень: {created}."
        ))
        for fields in ACCOUNTS:
            self.stdout.write(f"  {fields['username']}: {fields['phone']}")
