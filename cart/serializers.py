from rest_framework import serializers

from catalog.serializers import ProductSerializer

from .models import CartItem


class QuantitySerializer(serializers.Serializer):
    quantity = serializers.IntegerField(
        min_value=1, error_messages={"min_value": "Мінімальна кількість — 1."}
    )


class AddCartItemSerializer(QuantitySerializer):
    product = serializers.IntegerField(min_value=1)


class CartItemSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    subtotal = serializers.DecimalField(max_digits=None, decimal_places=2, read_only=True)

    class Meta:
        model = CartItem
        fields = ["id", "product", "quantity", "subtotal"]


class CartSerializer(serializers.Serializer):
    items = CartItemSerializer(many=True)
    total = serializers.DecimalField(max_digits=None, decimal_places=2)
