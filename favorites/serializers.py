from rest_framework import serializers

from catalog.models import Product
from catalog.serializers import ProductSerializer

from .models import Favorite


class AddFavoriteSerializer(serializers.Serializer):
    product = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.filter(is_active=True),
        error_messages={
            "does_not_exist": "Товар не знайдено або він недоступний.",
            "incorrect_type": "Вкажіть ідентифікатор товару.",
        },
    )


class FavoriteSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)

    class Meta:
        model = Favorite
        fields = ["id", "product", "created_at"]
