from secrets import randbelow

from django.conf import settings
from django.db import models


def generate_order_number():
    return 100_000_000 + randbelow(900_000_000)


class Order(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Нове"
        CONFIRMED = "confirmed", "Підтверджене"
        SHIPPED = "shipped", "Відправлене"
        DELIVERED = "delivered", "Доставлене"
        CANCELLED = "cancelled", "Скасоване"

    class Delivery(models.TextChoices):
        PICKUP = "pickup", "Самовивіз"
        NOVA_POSHTA = "nova_poshta", "Нова пошта"

    class Payment(models.TextChoices):
        ON_RECEIPT = "on_receipt", "При отриманні"
        PENDING = "pending", "Очікує оплати"
        PAID = "paid", "Оплату підтверджено"
        FAILED = "failed", "Оплату не завершено"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="orders"
    )
    number = models.PositiveIntegerField(unique=True, default=generate_order_number, editable=False)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.NEW)
    payment_status = models.CharField(
        max_length=12, choices=Payment.choices, default=Payment.ON_RECEIPT,
    )
    payment_reference = models.UUIDField(null=True, unique=True, editable=False)
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=13)
    delivery_method = models.CharField(max_length=12, choices=Delivery.choices)
    city = models.CharField(max_length=100, blank=True)
    np_branch = models.CharField(max_length=120, blank=True)
    comment = models.TextField(blank=True)
    total = models.DecimalField(max_digits=25, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("catalog.Product", on_delete=models.PROTECT)
    name = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()

    class Meta:
        ordering = ["id"]
