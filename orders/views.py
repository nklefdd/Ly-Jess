from django.db.models import prefetch_related_objects
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Order
from .serializers import CheckoutSerializer, OrderSerializer, OrderStatusSerializer
from .services import change_status, checkout, orders_for


class OrdersView(APIView):
    def get(self, request):
        queryset = orders_for(request.user).prefetch_related("items__product")
        order_status = request.query_params.get("status")
        if order_status:
            if order_status not in Order.Status.values:
                raise ValidationError({"status": ["Невідомий статус замовлення."]})
            queryset = queryset.filter(status=order_status)
        return Response(OrderSerializer(queryset, many=True).data)

    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = checkout(request.user, serializer.validated_data)
        prefetch_related_objects([order], "items__product")
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class OrderView(APIView):
    def get(self, request, pk):
        queryset = orders_for(request.user).prefetch_related("items__product")
        order = get_object_or_404(queryset, pk=pk)
        return Response(OrderSerializer(order).data)


class OrderStatusView(APIView):
    def patch(self, request, pk):
        serializer = OrderStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = change_status(request.user, pk, serializer.validated_data["status"])
        prefetch_related_objects([order], "items__product")
        return Response(OrderSerializer(order).data)
