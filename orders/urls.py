from django.urls import path

from .views import OrdersView, OrderStatusView, OrderView

urlpatterns = [
    path("orders", OrdersView.as_view()),
    path("orders/<int:pk>", OrderView.as_view()),
    path("orders/<int:pk>/status", OrderStatusView.as_view()),
]
