from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Favorite
from .serializers import AddFavoriteSerializer, FavoriteSerializer


class FavoritesView(APIView):
    def get(self, request):
        favorites = Favorite.objects.filter(user=request.user).select_related("product__category")
        return Response(FavoriteSerializer(favorites, many=True).data)

    def post(self, request):
        serializer = AddFavoriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        favorite, created = Favorite.objects.get_or_create(
            user=request.user, product=serializer.validated_data["product"]
        )
        response_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(FavoriteSerializer(favorite).data, status=response_status)


class FavoriteDetailView(APIView):
    def delete(self, request, product_id):
        favorite = get_object_or_404(Favorite, user=request.user, product_id=product_id)
        favorite.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
