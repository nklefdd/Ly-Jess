from django.contrib import admin, messages
from rest_framework.exceptions import APIException

from .models import Order, OrderItem
from .services import change_status


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    fields = ["product", "name", "price", "quantity"]
    readonly_fields = fields
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["number", "full_name", "status", "total", "delivery_method", "created_at"]
    list_filter = ["status", "delivery_method", "payment_status"]
    search_fields = ["full_name", "phone", "=number"]
    readonly_fields = [
        "number", "user", "status", "full_name", "phone", "delivery_method",
        "city", "np_branch", "comment", "total", "created_at", "payment_status",
    ]
    inlines = [OrderItemInline]
    actions = ["advance_orders", "cancel_orders"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def apply_status(self, request, queryset, target=None):
        for order_id, number in queryset.values_list("pk", "number"):
            try:
                change_status(request.user, order_id, target)
            except APIException as exc:
                self.message_user(request, f"№{number}: {exc.detail}", messages.WARNING)
            else:
                self.message_user(request, f"Замовлення №{number} оновлено.", messages.SUCCESS)

    @admin.action(description="Перевести вибрані замовлення до наступного статусу")
    def advance_orders(self, request, queryset):
        self.apply_status(request, queryset)

    @admin.action(description="Скасувати вибрані замовлення")
    def cancel_orders(self, request, queryset):
        self.apply_status(request, queryset, Order.Status.CANCELLED)
