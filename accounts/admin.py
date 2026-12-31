from django.contrib import admin
from django import forms
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserChangeForm
from .models import User
from audit.models import AuditLog
from audit.admin_mixins import _json_safe
from django.forms.models import model_to_dict


class StaffChangeForm(UserChangeForm):
    correction_reason = forms.CharField(required=False, max_length=500)

    class Media:
        js = ("audit/admin_correction.js",)

    def clean(self):
        cleaned = super().clean()
        if self.instance.pk and not cleaned.get("correction_reason", "").strip():
            self.add_error("correction_reason", "Enter a reason for this correction.")
        return cleaned


@admin.register(User)
class StaffUserAdmin(UserAdmin):
    form = StaffChangeForm
    list_display = ("username", "first_name", "last_name", "role", "phone", "is_active", "is_staff")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("username", "first_name", "last_name", "email", "phone")
    fieldsets = UserAdmin.fieldsets + (("Shop role", {"fields": ("role", "phone", "is_active_staff")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Shop role", {"fields": ("role", "phone", "is_active_staff")}),)

    def has_module_permission(self, request):
        return request.user.is_superuser or getattr(request.user, "role", None) == "admin"

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser or getattr(request.user, "role", None) == "admin"

    def has_add_permission(self, request):
        return request.user.is_superuser or getattr(request.user, "role", None) == "admin"

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser or getattr(request.user, "role", None) == "admin"

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser or getattr(request.user, "role", None) == "admin"

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        if obj is not None:
            return fieldsets + (("Correction", {"fields": ("correction_reason",)}),)
        return fieldsets

    def save_model(self, request, obj, form, change):
        before = _json_safe(model_to_dict(obj)) if change else None
        super().save_model(request, obj, form, change)
        AuditLog.objects.create(user=request.user, action="corrected" if change else "created",
            model_name=obj._meta.label, object_id=str(obj.pk),
            details={"reason": form.cleaned_data.get("correction_reason", ""),
                     "before": before, "after": _json_safe(model_to_dict(obj))})

