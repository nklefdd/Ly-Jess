from rest_framework import serializers

from accounts.serializers import normalize_phone
from catalog.serializers import photo_url

from .models import Order, OrderItem


class CheckoutSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(max_length=32)

    class Meta:
        model = Order
        fields = ["full_name", "phone", "delivery_method", "city", "np_branch", "comment"]
        extra_kwargs = {"comment": {"max_length": 2000}}

    def validate_phone(self, value):
        return normalize_phone(value)

    def validate(self, attrs):
        if attrs["delivery_method"] == Order.Delivery.PICKUP:
            attrs.update(city="", np_branch="")
            return attrs
        labels = {"city": "Вкажіть місто.", "np_branch": "Вкажіть відділення Нової пошти."}
        missing = {field: [message] for field, message in labels.items() if not attrs.get(field)}
        if missing:
            raise serializers.ValidationError(missing)
        return attrs


class OrderItemSerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()
    size = serializers.CharField(source="product.size", read_only=True)

    class Meta:
        model = OrderItem
        fields = ["product", "name", "price", "quantity", "image", "size"]

    def get_image(self, item):
        return photo_url(item.product.image)


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True)

    class Meta:
        model = Order
        fields = [
            "id", "number", "user", "status", "full_name", "phone", "delivery_method", "city",
            "np_branch", "comment", "total", "created_at", "items",
        ]


class OrderStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Order.Status.choices)
