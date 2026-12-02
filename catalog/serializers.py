from django.conf import settings
from rest_framework import serializers

from .models import Category, Product


class CategorySerializer(serializers.ModelSerializer):
    products_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "products_count"]


def photo_url(path):
    base = settings.IMAGE_BASE_URL
    if not path or not base or path.startswith(("http://", "https://")):
        return path
    return f"{base.rstrip('/')}/{path.lstrip('/')}"


class ProductSerializer(serializers.ModelSerializer):
    category = serializers.SlugRelatedField(slug_field="slug", queryset=Category.objects.all())
    category_name = serializers.CharField(source="category.name", read_only=True)
    image = serializers.CharField(read_only=True)
    images = serializers.ListField(
        child=serializers.CharField(max_length=255), max_length=10, required=False
    )

    class Meta:
        model = Product
        fields = [
            "id", "sku", "category", "category_name", "name", "brand", "size",
            "description", "price", "stock", "animal", "image", "images",
            "is_active", "updated_at",
        ]
        read_only_fields = ["updated_at"]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["image"] = photo_url(data["image"])
        data["images"] = [photo_url(path) for path in data["images"]]
        return data
