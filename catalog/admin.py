from django.contrib import admin

from .models import Category, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "slug"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["id", "sku", "name", "size", "brand", "category", "price", "stock", "is_active"]
    list_filter = ["category", "animal", "is_active"]
    search_fields = ["name", "brand", "sku"]
