from django.contrib import admin
from django.urls import include, path

from core.views import HealthView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health", HealthView.as_view()),
    path("api/", include("accounts.urls")),
    path("api/", include("bot.urls")),
    path("api/", include("orders.urls")),
    path("api/", include("catalog.urls")),
    path("api/", include("cart.urls")),
    path("api/", include("favorites.urls")),
]
