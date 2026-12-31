from django.contrib import admin
from .models import Category, Product, Supplier
from audit.admin_mixins import AuditedAdminMixin
from inventory.models import StockMovement


@admin.register(Category)
class CategoryAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ("name", "created_at")
    search_fields = ("name",)


@admin.register(Supplier)
class SupplierAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ("name", "contact_person", "phone", "email")
    search_fields = ("name", "contact_person", "phone", "email")


@admin.register(Product)
class ProductAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ("name", "sku", "category", "quantity", "cost_price", "selling_price", "is_active")
    list_filter = ("category", "is_active", "unit")
    search_fields = ("name", "sku", "barcode")
    list_editable = ("is_active",)

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if obj is not None:
            fields.append("quantity")
        return fields

    def save_model(self, request, obj, form, change):
        is_new = not change
        super().save_model(request, obj, form, change)
        if is_new and obj.quantity:
            StockMovement.objects.create(
                product=obj, movement_type="in", quantity=obj.quantity,
                reference=f"OPENING-{obj.sku}", note="Opening stock",
                created_by=request.user,
            )
