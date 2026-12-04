from django.db.models import prefetch_related_objects
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from .models import Order
from .nova_poshta import (
    CITY_PAGE_SIZE, RESULT_LIMIT, city_selection, delivery_points, directory_page, locker_map_page,
)
from .serializers import CheckoutSerializer, OrderSerializer, OrderStatusSerializer
from .services import change_status, checkout, orders_for


class DirectoryThrottle(UserRateThrottle):
    scope = "delivery_directory"
    rate = "90/min"


class DeliveryQuery(serializers.Serializer):
    q = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")


class CityQuery(DeliveryQuery):
    page = serializers.IntegerField(min_value=1, max_value=1000, default=1)


class BranchQuery(DeliveryQuery):
    city = serializers.UUIDField()
    kind = serializers.ChoiceField(choices=["branch", "locker"], required=False)
    limit = serializers.IntegerField(min_value=1, max_value=60, default=RESULT_LIMIT)


class LockerMapQuery(CityQuery):
    city = serializers.UUIDField()


class DeliveryCitiesView(APIView):
    throttle_classes = [DirectoryThrottle]

    def get(self, request):
        query = CityQuery(data=request.query_params)
        query.is_valid(raise_exception=True)
        term = query.validated_data["q"]
        if not term:
            return Response({"results": [], "next_page": None})
        page = query.validated_data["page"]
        cities, total = directory_page(
            "getCities", limit=CITY_PAGE_SIZE, FindByString=term, Page=str(page),
        )
        results = []
        for city in cities:
            if not city.get("Ref") or not city.get("Description"):
                continue
            name = city["Description"][:100]
            results.append({
                "id": city["Ref"], "name": name, "region": city.get("AreaDescription") or "",
                "selection": city_selection(city["Ref"], name),
            })
        has_more = (
            page * CITY_PAGE_SIZE < total if total is not None else len(cities) == CITY_PAGE_SIZE
        )
        return Response({"results": results, "next_page": page + 1 if has_more else None})


class DeliveryBranchesView(APIView):
    throttle_classes = [DirectoryThrottle]

    def get(self, request):
        query = BranchQuery(data=request.query_params)
        query.is_valid(raise_exception=True)
        data = query.validated_data
        points = delivery_points(str(data["city"]), data["q"], data.get("kind"), data["limit"])
        return Response(points)


class DeliveryLockerMapView(APIView):
    throttle_classes = [DirectoryThrottle]

    def get(self, request):
        query = LockerMapQuery(data=request.query_params)
        query.is_valid(raise_exception=True)
        data = query.validated_data
        return Response(locker_map_page(str(data["city"]), data["q"], data["page"]))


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
