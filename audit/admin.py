from django.contrib import admin
from .models import AuditLog
from .admin_mixins import AuditedAdminMixin


@admin.register(AuditLog)
class AuditLogAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ("created_at", "user", "action", "model_name", "object_id", "ip_address")
    list_filter = ("action", "model_name", "created_at")
    search_fields = ("user__username", "action", "model_name", "object_id")
    date_hierarchy = "created_at"
    readonly_fields = tuple(f.name for f in AuditLog._meta.fields)

