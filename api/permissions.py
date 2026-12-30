from rest_framework import permissions


class RolePermission(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        action = getattr(view, "action", None)
        if request.user.is_staff or request.user.role == "admin":
            return True
        if request.user.role == "manager":
            return True
        if request.user.role == "cashier":
            if request.method in ("GET", "HEAD", "OPTIONS"):
                return True
            if action in ("create", "update", "partial_destroy", "destroy"):
                return view.basename in ("sale", "saleitem", "printjob")
            return False
        return False
