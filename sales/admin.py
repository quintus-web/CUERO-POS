from django.contrib import admin
from .models import Sale, SaleItem, SaleReturn


class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0
    readonly_fields = ("product_name", "quantity", "unit_price", "total")


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ("transaction_id", "created_at", "cashier", "total", "payment_method", "status")
    list_filter = ("status", "payment_method", "created_at")
    search_fields = ("transaction_id", "offline_id", "customer_name", "customer_phone", "mpesa_reference")
    date_hierarchy = "created_at"
    readonly_fields = ("transaction_id", "created_at")
    inlines = (SaleItemInline,)


@admin.register(SaleReturn)
class SaleReturnAdmin(admin.ModelAdmin):
    list_display = ("sale", "refund_amount", "created_by", "created_at")
    search_fields = ("sale__transaction_id", "reason")
    date_hierarchy = "created_at"
