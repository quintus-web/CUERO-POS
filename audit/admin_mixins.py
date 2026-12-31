from django import forms
from django.core.exceptions import ValidationError
from django.forms.models import model_to_dict
from django.core.serializers.json import DjangoJSONEncoder
import json
from .models import AuditLog


class CorrectionReasonForm(forms.ModelForm):
    correction_reason = forms.CharField(
        required=False, max_length=500,
        help_text="Required when correcting an existing record.",
        widget=forms.Textarea(attrs={"rows": 2}),
    )

    class Media:
        js = ("audit/admin_correction.js",)

    def clean(self):
        cleaned = super().clean()
        if self.instance.pk and not cleaned.get("correction_reason", "").strip():
            self.add_error("correction_reason", "Enter a reason for this correction.")
        return cleaned


class AuditedAdminMixin:
    form = CorrectionReasonForm

    @staticmethod
    def _is_admin(request):
        return bool(request.user.is_authenticated and
                    (request.user.is_superuser or request.user.role == "admin"))

    def has_module_permission(self, request):
        return self._is_admin(request)

    def has_view_permission(self, request, obj=None):
        return self._is_admin(request)

    def has_add_permission(self, request):
        return self._is_admin(request)

    def has_change_permission(self, request, obj=None):
        return self._is_admin(request)

    def has_delete_permission(self, request, obj=None):
        return self._is_admin(request)

    def save_model(self, request, obj, form, change):
        before = _json_safe(model_to_dict(obj)) if change else None
        reason = form.cleaned_data.get("correction_reason", "")
        super().save_model(request, obj, form, change)
        AuditLog.objects.create(
            user=request.user,
            action="corrected" if change else "created",
            model_name=obj._meta.label,
            object_id=str(obj.pk),
            details={"reason": reason, "before": before,
                     "after": _json_safe(model_to_dict(obj))},
        )

    def delete_model(self, request, obj):
        AuditLog.objects.create(
            user=request.user, action="deleted", model_name=obj._meta.label,
            object_id=str(obj.pk), details={"record": _json_safe(model_to_dict(obj))},
        )
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        for obj in queryset:
            AuditLog.objects.create(
                user=request.user, action="deleted", model_name=obj._meta.label,
                object_id=str(obj.pk), details={"record": _json_safe(model_to_dict(obj))},
            )
        super().delete_queryset(request, queryset)


def _json_safe(value):
    return json.loads(json.dumps(value, cls=DjangoJSONEncoder))

