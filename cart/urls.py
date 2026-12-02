from django.urls import path

from .views import CartItemsView, CartItemView, CartView

urlpatterns = [
    path("cart", CartView.as_view()),
    path("cart/items", CartItemsView.as_view()),
    path("cart/items/<int:pk>", CartItemView.as_view()),
]
