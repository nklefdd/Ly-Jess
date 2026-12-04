from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import F
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError

from cart.models import Cart
from catalog.models import Product
from core.exceptions import ConflictError
from core.permissions import is_manager_or_admin

from .models import Order, OrderItem, generate_order_number

NEXT_STATUS = {
    Order.Status.NEW: Order.Status.CONFIRMED,
    Order.Status.CONFIRMED: Order.Status.SHIPPED,
    Order.Status.SHIPPED: Order.Status.DELIVERED,
}
CANCELLABLE = {Order.Status.NEW, Order.Status.CONFIRMED}


def orders_for(user):
    orders = Order.objects.all()
    return orders if is_manager_or_admin(user) else orders.filter(user=user)


def create_order(user, total, fields):
    for _ in range(5):
        number = generate_order_number()
        try:
            with transaction.atomic():
                return Order.objects.create(user=user, total=total, number=number, **fields)
        except IntegrityError:
            if not Order.objects.filter(number=number).exists():
                raise
    raise ConflictError("Не вдалося призначити номер замовлення. Спробуйте ще раз.")


@transaction.atomic
def checkout(user, fields):
    cart = Cart.objects.select_for_update().filter(user=user).first()
    entries = list(cart.items.all()) if cart else []
    if not entries:
        raise ValidationError({"cart": ["Кошик порожній."]})

    product_ids = [item.product_id for item in entries]
    products = {
        product.pk: product
        for product in Product.objects.select_for_update().filter(pk__in=product_ids).order_by("pk")
    }
    items = []
    total = Decimal("0.00")
    for entry in entries:
        product = products.get(entry.product_id)
        if not product or not product.is_active or product.stock < entry.quantity:
            raise ConflictError("Деякі товари недоступні або їх недостатньо на складі.")
        items.append(OrderItem(
            product=product, name=product.name, price=product.price, quantity=entry.quantity
        ))
        total += product.price * entry.quantity

    order = create_order(user, total, fields)
    for item in items:
        item.order = order
        Product.objects.filter(pk=item.product_id).update(stock=F("stock") - item.quantity)
    OrderItem.objects.bulk_create(items)
    cart.items.all().delete()
    return order


def cancel_order(order):
    for item in order.items.order_by("product_id"):
        Product.objects.filter(pk=item.product_id).update(stock=F("stock") + item.quantity)
    order.status = Order.Status.CANCELLED
    order.save(update_fields=["status"])


@transaction.atomic
def change_status(user, order_id, target=None):
    order = get_object_or_404(orders_for(user).select_for_update(), pk=order_id)
    if not is_manager_or_admin(user) and target != Order.Status.CANCELLED:
        raise PermissionDenied("Лише менеджер або адміністратор може змінювати статус замовлення.")
    if target == order.status:
        return order

    next_status = NEXT_STATUS.get(order.status)
    if target is None:
        if not next_status:
            raise ConflictError("Замовлення вже має кінцевий статус.")
        target = next_status
    if target == Order.Status.CANCELLED:
        if order.status not in CANCELLABLE:
            raise ConflictError("Скасувати можна лише замовлення, яке ще не відправили.")
        cancel_order(order)
        return order
    if target != next_status:
        raise ConflictError("Потрібно перейти до наступного статусу замовлення.")

    order.status = target
    order.save(update_fields=["status"])
    return order
