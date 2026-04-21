from django.contrib import admin

from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "price", "market", "collected_at")
    list_filter = ("market",)
    search_fields = ("name", "market")
    ordering = ("-collected_at",)
