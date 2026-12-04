import json
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db.models import Count, Min, Q
from django.db.models.deletion import ProtectedError
from django.db.models.functions import Lower
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from core.exceptions import ConflictError
from core.permissions import CanEditProducts, IsAdminOrReadOnly, is_manager_or_admin

from .models import Category, Product
from .serializers import CategorySerializer, ProductSerializer, photo_url

ORDERING_FIELDS = {"price", "-price", "name", "-name", "id", "-id"}


class CatalogPagination(PageNumberPagination):
    page_size = 24
    page_size_query_param = "page_size"
    max_page_size = 100


def parse_price(params, name):
    value = params.get(name)
    if value in (None, ""):
        return None
    try:
        price = Decimal(value)
    except InvalidOperation:
        raise ValidationError({name: ["Має бути числом."]})
    if not price.is_finite():
        raise ValidationError({name: ["Введіть скінченне число."]})
    if price < 0:
        raise ValidationError({name: ["Не може бути від'ємною."]})
    return price


class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    pagination_class = None

    def get_queryset(self):
        return Category.objects.annotate(
            products_count=Count("products", filter=Q(products__is_active=True))
        )

    def perform_destroy(self, instance):
        if instance.products.exists():
            raise ConflictError("Категорію з товарами видалити не можна.")
        instance.delete()


class BrandListView(APIView):
    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        brands = (
            Product.objects.filter(is_active=True)
            .exclude(brand="")
            .values(brand_key=Lower("brand"))
            .annotate(name=Min("brand"), products_count=Count("pk"))
            .order_by("brand_key")
            .values("name", "products_count")
        )
        image_file = settings.BASE_DIR / "data" / "brand_images.json"
        images = json.loads(image_file.read_text(encoding="utf-8"))
        for brand in brands:
            image_path = images.get(brand["name"])
            brand["image"] = photo_url(image_path)
            brand["image_path"] = image_path
        return Response(brands)


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [CanEditProducts]
    pagination_class = CatalogPagination

    def get_queryset(self):
        queryset = Product.objects.select_related("category")
        if not is_manager_or_admin(self.request.user):
            queryset = queryset.filter(is_active=True)
        if self.action == "list":
            queryset = self.filter_list(queryset, self.request.query_params)
        return queryset

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError as exc:
            raise ConflictError("Товар є в замовленні. Його можна деактивувати.") from exc

    def filter_list(self, queryset, params):
        if params.get("category"):
            queryset = queryset.filter(category__slug=params["category"])

        animal = params.get("animal")
        if animal:
            if animal not in Product.Animal.values:
                allowed = ", ".join(Product.Animal.values)
                raise ValidationError({"animal": [f"Допустимі значення: {allowed}."]})
            queryset = queryset.filter(animal=animal)

        if params.get("brand"):
            queryset = queryset.filter(brand__iexact=params["brand"])

        min_price = parse_price(params, "min_price")
        max_price = parse_price(params, "max_price")
        if min_price is not None:
            queryset = queryset.filter(price__gte=min_price)
        if max_price is not None:
            queryset = queryset.filter(price__lte=max_price)

        if params.get("in_stock") == "true":
            queryset = queryset.filter(stock__gt=0)

        search = params.get("search", "").strip().lower()
        if search:
            queryset = queryset.filter(search_text__contains=search)

        ordering = params.get("ordering")
        if ordering:
            if ordering not in ORDERING_FIELDS:
                allowed = ", ".join(sorted(ORDERING_FIELDS))
                raise ValidationError({"ordering": [f"Допустимі значення: {allowed}."]})
            queryset = queryset.order_by(ordering, "id")
        return queryset
