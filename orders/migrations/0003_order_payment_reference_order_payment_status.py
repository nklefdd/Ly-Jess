
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0002_order_number'),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='payment_reference',
            field=models.UUIDField(editable=False, null=True, unique=True),
        ),
        migrations.AddField(
            model_name='order',
            name='payment_status',
            field=models.CharField(choices=[('on_receipt', 'При отриманні'), ('pending', 'Очікує тестової оплати'), ('paid', 'Тестову оплату підтверджено'), ('failed', 'Тестову оплату не завершено')], default='on_receipt', max_length=12),
        ),
    ]
