from django.contrib import admin
from .models import PrintJob, PrintService


@admin.register(PrintService)
class PrintServiceAdmin(admin.ModelAdmin):
    list_display = ("name", "service_type", "price_per_unit", "is_active")
    list_filter = ("is_active", "service_type")
    search_fields = ("name",)


@admin.register(PrintJob)
class PrintJobAdmin(admin.ModelAdmin):
    list_display = ("created_at", "service", "quantity", "total", "cashier", "sale")
    list_filter = ("service", "created_at")
    search_fields = ("service__name", "cashier__username", "sale__transaction_id")
    date_hierarchy = "created_at"

