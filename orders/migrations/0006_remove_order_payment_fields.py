from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("orders", "0005_release_unpaid_orders"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="order",
            name="payment_reference",
        ),
        migrations.RemoveField(
            model_name="order",
            name="payment_status",
        ),
    ]
