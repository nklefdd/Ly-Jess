from rest_framework import serializers

from .models import Category, Product


class CategorySerializer(serializers.ModelSerializer):
    products_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "products_count"]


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
