
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('catalog', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Order',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('status', models.CharField(choices=[('new', 'Нове'), ('confirmed', 'Підтверджене'), ('shipped', 'Відправлене'), ('delivered', 'Доставлене'), ('cancelled', 'Скасоване')], default='new', max_length=12)),
                ('full_name', models.CharField(max_length=150)),
                ('phone', models.CharField(max_length=13)),
                ('delivery_method', models.CharField(choices=[('pickup', 'Самовивіз'), ('nova_poshta', 'Нова пошта')], max_length=12)),
                ('city', models.CharField(blank=True, max_length=100)),
                ('np_branch', models.CharField(blank=True, max_length=120)),
                ('comment', models.TextField(blank=True)),
                ('total', models.DecimalField(decimal_places=2, max_digits=25)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('user', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='orders', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-created_at', '-id'],
            },
        ),
        migrations.CreateModel(
            name='OrderItem',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200)),
                ('price', models.DecimalField(decimal_places=2, max_digits=10)),
                ('quantity', models.PositiveIntegerField()),
                ('order', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='orders.order')),
                ('product', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='catalog.product')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
    ]
