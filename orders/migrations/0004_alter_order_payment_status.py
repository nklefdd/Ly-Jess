
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0003_order_payment_reference_order_payment_status'),
    ]

    operations = [
        migrations.AlterField(
            model_name='order',
            name='payment_status',
            field=models.CharField(choices=[('on_receipt', 'При отриманні'), ('pending', 'Очікує оплати'), ('paid', 'Оплату підтверджено'), ('failed', 'Оплату не завершено')], default='on_receipt', max_length=12),
        ),
    ]
