from decimal import Decimal

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import Product

from .models import Cart, CartItem
from .serializers import (
    AddCartItemSerializer, CartItemSerializer, CartSerializer, QuantitySerializer,
)


def cart_items(user):
    return CartItem.objects.filter(cart__user=user)


def check_stock(product, quantity):
    if not product.is_active or product.stock == 0:
        raise ValidationError({"product": ["Цей товар зараз недоступний."]})
    if quantity > product.stock:
        raise ValidationError({"quantity": ["Кількість перевищує залишок на складі."]})


class CartView(APIView):
    def get(self, request):
        items = list(cart_items(request.user).select_related("product__category"))
        total = sum((item.subtotal for item in items), Decimal("0.00"))
        return Response(CartSerializer({"items": items, "total": total}).data)

    @transaction.atomic
    def delete(self, request):
        cart = Cart.objects.select_for_update().filter(user=request.user).first()
        if cart:
            cart.items.all().delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CartItemsView(APIView):
    @transaction.atomic
    def post(self, request):
        serializer = AddCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        cart, _ = Cart.objects.select_for_update().get_or_create(user=request.user)
        product = Product.objects.select_for_update().filter(pk=data["product"]).first()
        if product is None:
            raise ValidationError({"product": ["Товар не знайдено."]})

        item = cart.items.filter(product=product).first()
        quantity = data["quantity"] + (item.quantity if item else 0)
        check_stock(product, quantity)
        if item is None:
            item = cart.items.create(product=product, quantity=quantity)
        else:
            item.quantity = quantity
            item.save(update_fields=["quantity"])
        return Response(CartItemSerializer(item).data, status=status.HTTP_201_CREATED)


class CartItemView(APIView):
    @transaction.atomic
    def patch(self, request, pk):
        item = self.lock_item(request.user, pk)
        serializer = QuantitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        quantity = serializer.validated_data["quantity"]
        product = Product.objects.select_for_update().get(pk=item.product_id)
        check_stock(product, quantity)
        item.quantity = quantity
        item.save(update_fields=["quantity"])
        return Response(status=status.HTTP_204_NO_CONTENT)

    @transaction.atomic
    def delete(self, request, pk):
        self.lock_item(request.user, pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @staticmethod
    def lock_item(user, pk):
        cart = get_object_or_404(Cart.objects.select_for_update(), user=user)
        return get_object_or_404(cart.items, pk=pk)
