from django.contrib import admin
from .models import PurchaseItem, PurchaseOrder
from audit.admin_mixins import AuditedAdminMixin


class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 0
    readonly_fields = tuple(f.name for f in PurchaseItem._meta.fields)


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "supplier", "status", "total_cost", "created_by", "created_at", "received_at")
    list_filter = ("status", "created_at")
    search_fields = ("supplier__name", "id")
    date_hierarchy = "created_at"
    inlines = (PurchaseItemInline,)
    readonly_fields = ("status", "total_cost", "received_at")

    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.status == "received":
            return False
        return super().has_delete_permission(request, obj)


@admin.register(PurchaseItem)
class PurchaseItemAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ("purchase_order", "product", "quantity", "unit_cost", "total_cost")
    search_fields = ("product__name", "purchase_order__supplier__name")
    readonly_fields = tuple(f.name for f in PurchaseItem._meta.fields)

