from rest_framework import permissions


class RolePermission(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        action = getattr(view, "action", None)
        if request.user.is_superuser or request.user.role == "admin":
            return True
        if request.method in ("GET", "HEAD", "OPTIONS"):
            basename = getattr(view, "basename", "")
            if request.user.role == "manager":
                return basename not in ("user", "auditlog", "systemsetting")
            if request.user.role == "cashier":
                if action == "summary":
                    return True
                return basename in ("sale", "salereturn", "product", "category", "printservice", "customer")
            return False

        # Corrections are admin-only, regardless of serializer or frontend UI.
        if action in ("update", "partial_update", "destroy"):
            return False

        if request.user.role == "manager":
            if action in ("receive", "return_sale"):
                return True
            return action == "create" and getattr(view, "basename", "") in {
                "category", "supplier", "product", "sale", "salereturn", "printservice",
                "printjob", "purchaseorder", "purchaseitem", "expense", "customer", "stockadjustment",
            }

        if request.user.role == "cashier":
            return action == "create" and getattr(view, "basename", "") in ("sale", "printjob", "customer")
        return False
