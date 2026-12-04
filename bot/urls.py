from django.urls import path

from . import views

urlpatterns = [
    path("discord/link-code", views.LinkCodeView.as_view()),
    path("discord/link", views.DiscordLinkView.as_view()),
    path("products/<int:pk>/stock-alert", views.StockAlertView.as_view()),
]
