from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=50, unique=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "категорія"
        verbose_name_plural = "категорії"

    def __str__(self):
        return self.name


class Product(models.Model):
    class Animal(models.TextChoices):
        DOG = "dog", "Собаки"
        CAT = "cat", "Коти"
        RODENT = "rodent", "Гризуни"
        BIRD = "bird", "Птахи"
        OTHER = "other", "Інше"

    sku = models.CharField("артикул", max_length=50, unique=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    name = models.CharField(max_length=200)
    brand = models.CharField(max_length=100, blank=True)
    size = models.CharField("фасування", max_length=50, blank=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    stock = models.PositiveIntegerField(default=0)
    animal = models.CharField(max_length=10, choices=Animal.choices, default=Animal.OTHER)
    # Шляхи до фото відносно папки frontend, перше фото - титульне.
    images = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)
    # Назва, бренд і опис у нижньому регістрі для пошуку: SQLite не вміє
    # шукати без урахування регістру по кирилиці.
    search_text = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["id"]
        verbose_name = "товар"
        verbose_name_plural = "товари"

    def __str__(self):
        return f"{self.name} {self.size}".strip()

    def save(self, *args, **kwargs):
        self.search_text = f"{self.name} {self.brand} {self.description}".lower()
        super().save(*args, **kwargs)

    @property
    def image(self):
        return self.images[0] if self.images else None
