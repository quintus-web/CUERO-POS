from django.contrib import admin
from .models import PrintJob, PrintService
from audit.admin_mixins import AuditedAdminMixin


@admin.register(PrintService)
class PrintServiceAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ("name", "service_type", "price_per_unit", "is_active")
    list_filter = ("is_active", "service_type")
    search_fields = ("name",)


@admin.register(PrintJob)
class PrintJobAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ("created_at", "service", "quantity", "total", "cashier", "sale")
    list_filter = ("service", "created_at")
    search_fields = ("service__name", "cashier__username", "sale__transaction_id")
    date_hierarchy = "created_at"

