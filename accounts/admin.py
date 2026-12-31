from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class StaffUserAdmin(UserAdmin):
    list_display = ("username", "first_name", "last_name", "role", "phone", "is_active", "is_staff")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("username", "first_name", "last_name", "email", "phone")
    fieldsets = UserAdmin.fieldsets + (("Shop role", {"fields": ("role", "phone", "is_active_staff")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Shop role", {"fields": ("role", "phone", "is_active_staff")}),)

