from django.contrib import admin
from .models import Customer
from audit.admin_mixins import AuditedAdminMixin


@admin.register(Customer)
class CustomerAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ("name", "phone", "email", "created_at")
    search_fields = ("name", "phone", "email")

