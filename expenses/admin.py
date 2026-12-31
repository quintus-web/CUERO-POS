from django.contrib import admin
from .models import Expense
from audit.admin_mixins import AuditedAdminMixin


@admin.register(Expense)
class ExpenseAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ("incurred_on", "category", "description", "amount", "created_by")
    list_filter = ("category", "incurred_on")
    search_fields = ("description", "created_by__username")
    date_hierarchy = "incurred_on"

