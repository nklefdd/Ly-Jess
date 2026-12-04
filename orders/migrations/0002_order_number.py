from secrets import randbelow

from django.db import migrations, models

import orders.models


def populate_numbers(apps, schema_editor):
    Order = apps.get_model("orders", "Order")
    orders = Order.objects.using(schema_editor.connection.alias).order_by("pk")
    used = set()
    for pk in orders.values_list("pk", flat=True).iterator(chunk_size=1000):
        number = 100_000_000 + randbelow(900_000_000)
        while number in used:
            number = 100_000_000 + randbelow(900_000_000)
        used.add(number)
        orders.filter(pk=pk).update(number=number)


class Migration(migrations.Migration):
    dependencies = [("orders", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="order",
            name="number",
            field=models.PositiveIntegerField(null=True, editable=False),
        ),
        migrations.RunPython(populate_numbers, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="order",
            name="number",
            field=models.PositiveIntegerField(
                default=orders.models.generate_order_number, editable=False, unique=True
            ),
        ),
    ]
