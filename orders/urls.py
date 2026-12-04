from django.urls import path

from . import views

urlpatterns = [
    path("delivery/cities", views.DeliveryCitiesView.as_view()),
    path("delivery/branches", views.DeliveryBranchesView.as_view()),
    path("delivery/lockers", views.DeliveryLockerMapView.as_view()),
    path("orders", views.OrdersView.as_view()),
    path("orders/<int:pk>", views.OrderView.as_view()),
    path("orders/<int:pk>/status", views.OrderStatusView.as_view()),
]
