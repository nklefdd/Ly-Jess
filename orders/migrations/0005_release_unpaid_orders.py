from django.db import migrations
from django.db.models import F


def release_unpaid_orders(apps, schema_editor):
    Order = apps.get_model("orders", "Order")
    Cart = apps.get_model("cart", "Cart")
    CartItem = apps.get_model("cart", "CartItem")
    Product = apps.get_model("catalog", "Product")
    database = schema_editor.connection.alias
    orders = Order.objects.using(database).filter(
        payment_status="pending", payment_reference__isnull=False, status__in=["new", "confirmed"],
    )
    for order in orders.iterator():
        cart = None
        if order.user_id is not None:
            cart, _ = Cart.objects.using(database).get_or_create(user_id=order.user_id)
        for item in order.items.using(database).order_by("product_id"):
            product = Product.objects.using(database).filter(pk=item.product_id)
            product.update(stock=F("stock") + item.quantity)
            stock = product.filter(is_active=True).values_list("stock", flat=True).first()
            if cart is None or stock is None:
                continue
            entry, created = CartItem.objects.using(database).get_or_create(
                cart=cart, product_id=item.product_id, defaults={"quantity": item.quantity},
            )
            if not created and entry.quantity < stock:
                entry.quantity = min(stock, entry.quantity + item.quantity)
                entry.save(using=database, update_fields=["quantity"])
        Order.objects.using(database).filter(pk=order.pk).update(
            status="cancelled", payment_status="failed",
        )


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0004_alter_order_payment_status"),
        ("cart", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(release_unpaid_orders, migrations.RunPython.noop),
    ]
