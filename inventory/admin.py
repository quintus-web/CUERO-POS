from django.contrib import admin
from .models import StockAdjustment, StockMovement
from audit.admin_mixins import AuditedAdminMixin


@admin.register(StockMovement)
class StockMovementAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ("created_at", "product", "movement_type", "quantity", "reference", "created_by")
    list_filter = ("movement_type", "created_at")
    search_fields = ("product__name", "product__sku", "reference", "note")
    date_hierarchy = "created_at"
    readonly_fields = tuple(f.name for f in StockMovement._meta.fields)


@admin.register(StockAdjustment)
class StockAdjustmentAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ("created_at", "product", "adjustment_type", "quantity", "adjusted_by")
    list_filter = ("adjustment_type", "created_at")
    search_fields = ("product__name", "product__sku", "reason")
    date_hierarchy = "created_at"
    readonly_fields = tuple(f.name for f in StockAdjustment._meta.fields)

    def has_delete_permission(self, request, obj=None):
        return False

