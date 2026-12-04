from django.core.signing import BadSignature
from rest_framework import serializers

from accounts.serializers import normalize_phone
from catalog.serializers import photo_url

from .models import Order, OrderItem
from .nova_poshta import verified_city_name


class CheckoutSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(max_length=32)
    city_selection = serializers.CharField(
        max_length=900, required=False, allow_blank=True, write_only=True,
    )
    payment_method = serializers.ChoiceField(
        choices=["on_receipt"], required=False, write_only=True,
    )
    nova_poshta_kind = serializers.ChoiceField(
        choices=["branch", "locker"], required=False, write_only=True,
    )

    class Meta:
        model = Order
        fields = [
            "full_name", "phone", "delivery_method", "city", "np_branch", "comment",
            "nova_poshta_kind", "payment_method", "city_selection",
        ]
        extra_kwargs = {"comment": {"max_length": 2000}}

    def validate_phone(self, value):
        return normalize_phone(value)

    def validate(self, attrs):
        attrs.pop("payment_method", None)
        is_locker = attrs.pop("nova_poshta_kind", None) == "locker"
        selection = attrs.pop("city_selection", "")
        if attrs["delivery_method"] == Order.Delivery.PICKUP:
            attrs.update(city="", np_branch="")
            return attrs
        point_error = "Вкажіть поштомат." if is_locker else "Вкажіть відділення Нової пошти."
        missing = {}
        try:
            if verified_city_name(selection) != attrs.get("city"):
                missing["city"] = ["Виберіть місто зі списку Нової пошти."]
        except BadSignature:
            missing["city"] = ["Виберіть місто зі списку Нової пошти."]
        if not attrs.get("np_branch"):
            missing["np_branch"] = [point_error]
        if missing:
            raise serializers.ValidationError(missing)
        point = attrs["np_branch"]
        if is_locker and not point.casefold().startswith("поштомат"):
            point = f"Поштомат {point}"
            if len(point) > self.fields["np_branch"].max_length:
                raise serializers.ValidationError({"np_branch": ["Скоротіть адресу поштомата."]})
            attrs["np_branch"] = point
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
            "np_branch", "comment", "total", "created_at", "items", "payment_status",
        ]


class OrderStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Order.Status.choices)
