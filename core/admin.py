from django.contrib import admin
from .models import SystemSetting
from audit.admin_mixins import AuditedAdminMixin


@admin.register(SystemSetting)
class SystemSettingAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ("key", "updated_at")
    search_fields = ("key",)

