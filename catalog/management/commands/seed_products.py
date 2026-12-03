import json
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalog.models import Category, Product

ANIMAL_BY_CATEGORY = {
    "dogs": Product.Animal.DOG,
    "cats": Product.Animal.CAT,
    "rodents": Product.Animal.RODENT,
    "birds": Product.Animal.BIRD,
}


def stock_for(number):
    return 0 if number % 13 == 0 else 5 + (number * 7) % 30


class Command(BaseCommand):
    help = "Завантажує категорії й товари з data/products.json у базу даних."

    def add_arguments(self, parser):
        parser.add_argument("--reset-stock", action="store_true",
                            help="Оновити залишки вже існуючих товарів.")
        parser.add_argument(
            "--file",
            default=str(Path(settings.BASE_DIR) / "data" / "products.json"),
            help="Шлях до JSON-файлу з товарами.",
        )

    def handle(self, *args, **options):
        path = Path(options["file"])
        if not path.is_file():
            raise CommandError(f"Файл не знайдено: {path}")
        data = json.loads(path.read_text(encoding="utf-8"))

        created = updated = 0
        with transaction.atomic():
            categories = {}
            for item in data["categories"]:
                category, _ = Category.objects.update_or_create(
                    slug=item["slug"], defaults={"name": item["name"]}
                )
                categories[category.slug] = category

            counters = {}
            for item in data["products"]:
                slug = item["category"]
                if slug not in categories:
                    raise CommandError(f"Невідома категорія: {slug}")
                counters[slug] = counters.get(slug, 0) + 1
                number = counters[slug]

                images = item.get("images") or ([item["image"]] if item.get("image") else [])
                sku = item.get("sku") or f"{slug}-{number:02d}"
                stock = item.get("stock", stock_for(number))
                if type(stock) is not int or not 0 <= stock <= 2_147_483_647:
                    raise CommandError(f"{sku}: некоректний "
                                       "залишок.")
                defaults = {
                    "category": categories[slug],
                    "name": item["name"],
                    "brand": item.get("brand", ""),
                    "size": item.get("size", ""),
                    "description": item.get("description", ""),
                    "price": Decimal(str(item["price"])),
                    "animal": ANIMAL_BY_CATEGORY.get(slug, Product.Animal.OTHER),
                    "images": images,
                }
                if options["reset_stock"]:
                    defaults["stock"] = stock
                _, is_new = Product.objects.update_or_create(
                    sku=sku, defaults=defaults, create_defaults={**defaults, "stock": stock}
                )
                if is_new:
                    created += 1
                else:
                    updated += 1

        self.stdout.write(self.style.SUCCESS(
            f"Категорій: {len(categories)}. Товарів створено: {created}, оновлено: {updated}."
        ))
