from django.urls import path

from .views import FavoriteDetailView, FavoritesView

urlpatterns = [
    path("favorites", FavoritesView.as_view()),
    path("favorites/<int:product_id>", FavoriteDetailView.as_view()),
]
