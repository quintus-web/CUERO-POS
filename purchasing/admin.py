from django.contrib import admin
from .models import PurchaseItem, PurchaseOrder


class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 0


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ("id", "supplier", "status", "total_cost", "created_by", "created_at", "received_at")
    list_filter = ("status", "created_at")
    search_fields = ("supplier__name", "id")
    date_hierarchy = "created_at"
    inlines = (PurchaseItemInline,)


@admin.register(PurchaseItem)
class PurchaseItemAdmin(admin.ModelAdmin):
    list_display = ("purchase_order", "product", "quantity", "unit_cost", "total_cost")
    search_fields = ("product__name", "purchase_order__supplier__name")

