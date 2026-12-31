from django.contrib import admin
from .models import Expense


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("incurred_on", "category", "description", "amount", "created_by")
    list_filter = ("category", "incurred_on")
    search_fields = ("description", "created_by__username")
    date_hierarchy = "incurred_on"

