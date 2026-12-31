from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from django.http import JsonResponse
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from api.views import CurrentUserView

def health(request):
    return JsonResponse({"status": "ok"})

from api.views import (UserViewSet, CategoryViewSet, SupplierViewSet, ProductViewSet, StockMovementViewSet,
                   SaleViewSet, SaleReturnViewSet, PrintServiceViewSet, PrintJobViewSet,
                   PurchaseOrderViewSet, PurchaseItemViewSet, ExpenseViewSet, AuditLogViewSet,
                   SystemSettingViewSet, ReportViewSet, CustomerViewSet, StockAdjustmentViewSet)

router = DefaultRouter()
router.register(r"users", UserViewSet, basename="user")
router.register(r"categories", CategoryViewSet, basename="category")
router.register(r"suppliers", SupplierViewSet, basename="supplier")
router.register(r"products", ProductViewSet, basename="product")
router.register(r"stock-movements", StockMovementViewSet, basename="stockmovement")
router.register(r"sales", SaleViewSet, basename="sale")
router.register(r"sale-returns", SaleReturnViewSet, basename="salereturn")
router.register(r"print-services", PrintServiceViewSet, basename="printservice")
router.register(r"print-jobs", PrintJobViewSet, basename="printjob")
router.register(r"purchase-orders", PurchaseOrderViewSet, basename="purchaseorder")
router.register(r"purchase-items", PurchaseItemViewSet, basename="purchaseitem")
router.register(r"expenses", ExpenseViewSet, basename="expense")
router.register(r"audit-logs", AuditLogViewSet, basename="auditlog")
router.register(r"customers", CustomerViewSet, basename="customer")
router.register(r"settings", SystemSettingViewSet, basename="systemsetting")
router.register(r"stock-adjustments", StockAdjustmentViewSet, basename="stockadjustment")

urlpatterns = [
    path("health/", health, name="health"),
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    path("api/auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/auth/me/", CurrentUserView.as_view(), name="current-user"),
    path("api/reports/summary/", ReportViewSet.as_view({"get": "summary"}), name="reports-summary"),
    path("api/reports/sales-by-day/", ReportViewSet.as_view({"get": "sales_by_day"}), name="reports-sales-by-day"),
    path("api/reports/pnl/", ReportViewSet.as_view({"get": "pnl"}), name="reports-pnl"),
    path("api/reports/daily-pdf/", ReportViewSet.as_view({"get": "daily_pdf"}), name="reports-daily-pdf"),
]
