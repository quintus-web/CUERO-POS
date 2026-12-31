from django.contrib import admin
from django.core.exceptions import ValidationError
from .models import Sale, SaleItem, SaleReturn
from audit.admin_mixins import AuditedAdminMixin
from audit.admin_mixins import CorrectionReasonForm


class SaleCorrectionForm(CorrectionReasonForm):
    def clean(self):
        cleaned = super().clean()
        if not all(key in cleaned for key in ("total", "cash_amount", "mpesa_amount", "payment_method")):
            return cleaned
        total = cleaned["total"]
        cash = cleaned["cash_amount"]
        mpesa = cleaned["mpesa_amount"]
        method = cleaned["payment_method"]
        if cash + mpesa != total:
            raise ValidationError("Cash and M-Pesa amounts must add up to the sale total.")
        if method == "cash" and (cash != total or mpesa):
            raise ValidationError("A cash sale must be fully paid in cash.")
        if method == "mpesa" and (mpesa != total or cash):
            raise ValidationError("An M-Pesa sale must be fully paid by M-Pesa.")
        if method == "split" and (cash <= 0 or mpesa <= 0):
            raise ValidationError("A split sale must include cash and M-Pesa amounts.")
        return cleaned


class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0
    readonly_fields = ("product_name", "quantity", "unit_price", "unit_cost", "total")


@admin.register(Sale)
class SaleAdmin(AuditedAdminMixin, admin.ModelAdmin):
    form = SaleCorrectionForm
    list_display = ("transaction_id", "created_at", "cashier", "total", "payment_method", "status")
    list_filter = ("status", "payment_method", "created_at")
    search_fields = ("transaction_id", "offline_id", "customer_name", "customer_phone", "mpesa_reference")
    date_hierarchy = "created_at"
    readonly_fields = ("transaction_id", "created_at", "status")
    inlines = (SaleItemInline,)

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SaleReturn)
class SaleReturnAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ("sale", "refund_amount", "created_by", "created_at")
    search_fields = ("sale__transaction_id", "reason")
    date_hierarchy = "created_at"

    def has_delete_permission(self, request, obj=None):
        return False
