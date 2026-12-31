from django.db import transaction
from django.db.models import Sum, F
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters

from accounts.models import User
from products.models import Category, Supplier, Product
from inventory.models import StockMovement, StockAdjustment
from sales.models import Sale, SaleItem, SaleReturn
from printing.models import PrintService, PrintJob
from purchasing.models import PurchaseOrder, PurchaseItem
from expenses.models import Expense
from audit.models import AuditLog
from customers.models import Customer
from core.models import SystemSetting

from api.serializers import (UserSerializer, CategorySerializer, SupplierSerializer, ProductSerializer, CustomerSerializer,
                            StockMovementSerializer, StockAdjustmentSerializer, SaleSerializer, SaleCreateSerializer, SaleReturnSerializer,
                            PrintServiceSerializer, PrintJobSerializer, PurchaseOrderSerializer, PurchaseItemSerializer,
                            ExpenseSerializer, AuditLogSerializer, SystemSettingSerializer)
from api.permissions import RolePermission


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by("username")
    serializer_class = UserSerializer
    permission_classes = [RolePermission]
    filterset_fields = ["role", "is_active"]


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all().order_by("name")
    serializer_class = CategorySerializer
    permission_classes = [RolePermission]
    filterset_fields = ["name"]


class SupplierViewSet(viewsets.ModelViewSet):
    queryset = Supplier.objects.all().order_by("name")
    serializer_class = SupplierSerializer
    permission_classes = [RolePermission]


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.select_related("category", "supplier").all().order_by("name")
    serializer_class = ProductSerializer
    permission_classes = [RolePermission]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["category", "supplier", "is_active"]
    search_fields = ["name", "sku", "barcode"]
    ordering_fields = ["name", "selling_price", "quantity", "created_at"]

    @transaction.atomic
    def perform_create(self, serializer):
        product = serializer.save()
        if product.quantity:
            StockMovement.objects.create(
                product=product, movement_type="in", quantity=product.quantity,
                reference=f"OPENING-{product.sku}", note="Opening stock",
                created_by=self.request.user,
            )

    @action(detail=False, methods=["get"])
    def low_stock(self, request):
        qs = self.get_queryset().filter(quantity__lte=F("reorder_level"))
        return Response(self.get_serializer(qs, many=True).data)


class StockMovementViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = StockMovement.objects.select_related("product", "created_by").all()
    serializer_class = StockMovementSerializer
    permission_classes = [RolePermission]
    filterset_fields = ["product", "movement_type"]


class SaleViewSet(viewsets.ModelViewSet):
    queryset = Sale.objects.select_related("cashier").prefetch_related("items__product").all()
    serializer_class = SaleSerializer
    permission_classes = [RolePermission]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["payment_method", "status", "cashier", "is_synced"]
    ordering_fields = ["created_at", "total"]

    def get_serializer_class(self):
        if self.action == "create":
            return SaleCreateSerializer
        return SaleSerializer

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        offline_id = request.data.get("offline_id")
        if offline_id:
            existing = Sale.objects.filter(offline_id=offline_id).first()
            if existing:
                return Response({"detail": "Duplicate transaction already synced.", "id": existing.id}, status=status.HTTP_409_CONFLICT)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        items = serializer.validated_data.pop("items")
        offline_id = serializer.validated_data.get("offline_id")
        if offline_id:
            if Sale.objects.filter(offline_id=offline_id).exists():
                existing = Sale.objects.get(offline_id=offline_id)
                return Response({"detail": "Duplicate transaction already synced.", "id": existing.id}, status=status.HTTP_409_CONFLICT)
        data = dict(serializer.validated_data)
        data["cashier"] = request.user
        sale = Sale.objects.create(**data)
        for item in items:
            product = item["product"]
            qty = item["quantity"]
            if product.quantity < qty:
                transaction.set_rollback(True)
                return Response({"detail": f"Insufficient stock for {product.name}"}, status=status.HTTP_400_BAD_REQUEST)
            SaleItem.objects.create(sale=sale, product=product, product_name=product.name,
                                    quantity=qty, unit_price=item["unit_price"], total=item["total"])
            product.quantity -= qty
            product.save()
            StockMovement.objects.create(product=product, movement_type="out", quantity=qty,
                                         reference=str(sale.transaction_id), created_by=sale.cashier,
                                         note="Sale")
        return Response(SaleSerializer(sale).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def return_sale(self, request, pk=None):
        sale = self.get_object()
        reason = request.data.get("reason", "")
        amount = request.data.get("amount")
        if not amount:
            return Response({"detail": "amount required"}, status=status.HTTP_400_BAD_REQUEST)
        ret = SaleReturn.objects.create(sale=sale, reason=reason, refund_amount=amount, created_by=request.user)
        sale.status = "returned"
        sale.save()
        return Response(SaleReturnSerializer(ret).data, status=status.HTTP_201_CREATED)


class SaleReturnViewSet(viewsets.ModelViewSet):
    queryset = SaleReturn.objects.select_related("sale", "created_by").all()
    serializer_class = SaleReturnSerializer
    permission_classes = [RolePermission]


class PrintServiceViewSet(viewsets.ModelViewSet):
    queryset = PrintService.objects.all().order_by("name")
    serializer_class = PrintServiceSerializer
    permission_classes = [RolePermission]


class PrintJobViewSet(viewsets.ModelViewSet):
    queryset = PrintJob.objects.select_related("service", "cashier", "sale").all()
    serializer_class = PrintJobSerializer
    permission_classes = [RolePermission]
    filterset_fields = ["service"]

    def perform_create(self, serializer):
        serializer.save(cashier=self.request.user)


class PurchaseOrderViewSet(viewsets.ModelViewSet):
    queryset = PurchaseOrder.objects.select_related("supplier", "created_by").all()
    serializer_class = PurchaseOrderSerializer
    permission_classes = [RolePermission]
    filterset_fields = ["supplier", "status"]

    @action(detail=True, methods=["post"])
    def receive(self, request, pk=None):
        po = self.get_object()
        if po.status != "draft":
            return Response({"detail": "Already processed"}, status=400)
        with transaction.atomic():
            for it in po.items.all():
                it.product.quantity += it.quantity
                it.product.save()
                StockMovement.objects.create(product=it.product, movement_type="in", quantity=it.quantity, reference=str(po.id), created_by=request.user, note="Purchase received")
            po.status = "received"
            po.received_at = timezone.now() if False else None
            from django.utils import timezone as tz
            po.received_at = tz.now()
            po.save()
        return Response(PurchaseOrderSerializer(po).data)


class PurchaseItemViewSet(viewsets.ModelViewSet):
    queryset = PurchaseItem.objects.select_related("purchase_order", "product").all()
    serializer_class = PurchaseItemSerializer
    permission_classes = [RolePermission]


class ExpenseViewSet(viewsets.ModelViewSet):
    queryset = Expense.objects.select_related("created_by").all()
    serializer_class = ExpenseSerializer
    permission_classes = [RolePermission]
    filterset_fields = ["category"]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related("user").all()
    serializer_class = AuditLogSerializer
    permission_classes = [RolePermission]


class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all().order_by("name")
    serializer_class = CustomerSerializer
    permission_classes = [RolePermission]
    filterset_fields = []


class StockAdjustmentViewSet(viewsets.ModelViewSet):
    queryset = StockAdjustment.objects.select_related("product", "adjusted_by").all()
    serializer_class = StockAdjustmentSerializer
    permission_classes = [RolePermission]
    filterset_fields = ["product", "adjustment_type"]

    def get_permissions(self):
        if self.action in ("create", "update", "partial_destroy", "destroy"):
            from rest_framework.permissions import IsAuthenticated
            # only manager/admin
            class MgrPerm(RolePermission):
                def has_permission(self, request, view):
                    return super().has_permission(request, view) and (request.user.role in ("manager", "admin") or request.user.is_staff)
            return [MgrPerm()]
        return [RolePermission()]

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        data = request.data
        product = Product.objects.select_for_update().get(pk=data["product"])
        adj_type = data["adjustment_type"]
        qty = int(data["quantity"])
        reason = data["reason"]
        if qty <= 0:
            return Response({"detail": "quantity must be positive"}, status=400)
        prev = product.quantity
        if adj_type == "increase":
            new_qty = prev + qty
        else:
            new_qty = prev - qty
            if new_qty < 0:
                return Response({"detail": "Cannot reduce below zero"}, status=400)
        product.quantity = new_qty
        product.save()
        adj = StockAdjustment.objects.create(product=product, adjustment_type=adj_type, quantity=qty, reason=reason,
                                             previous_quantity=prev, resulting_quantity=new_qty, adjusted_by=request.user)
        StockMovement.objects.create(product=product, movement_type="adjustment", quantity=qty if adj_type=="increase" else -qty,
                                     reference=str(adj.id), created_by=request.user, note=reason)
        return Response(StockAdjustmentSerializer(adj).data, status=201)


class SystemSettingViewSet(viewsets.ModelViewSet):
    queryset = SystemSetting.objects.all()
    serializer_class = SystemSettingSerializer
    permission_classes = [RolePermission]


class ReportViewSet(viewsets.ViewSet):
    permission_classes = [RolePermission]

    def summary(self, request):
        from django.db.models import Q
        from datetime import datetime, timedelta, timezone
        today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        sales = Sale.objects.filter(created_at__gte=today_start, status__in=["completed", "returned"])
        data = {
            "today_sales": float(sales.aggregate(t=Sum("total"))["t"] or 0),
            "today_transactions": sales.count(),
            "total_sales": float(Sale.objects.filter(status__in=["completed", "returned"]).aggregate(t=Sum("total"))["t"] or 0),
            "total_transactions": Sale.objects.count(),
            "low_stock": Product.objects.filter(quantity__lte=F("reorder_level")).count(),
            "stock_value": float(Product.objects.aggregate(t=Sum(F("quantity") * F("cost_price")))["t"] or 0),
            "today_expenses": float(Expense.objects.filter(incurred_on__gte=today_start.date()).aggregate(t=Sum("amount"))["t"] or 0),
        }
        return Response(data)

    def sales_by_day(self, request):
        from django.db.models.functions import TruncDay
        from django.db.models import Count
        from datetime import timedelta
        days = int(request.query_params.get("days", 14))
        cutoff = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days)
        qs = Sale.objects.filter(created_at__gte=cutoff, status__in=["completed", "returned"])
        rows = (qs.annotate(day=TruncDay("created_at"))
                 .values("day").annotate(total=Sum("total"), count=Count("id"))
                 .order_by("day"))
        return Response([{"day": r["day"].isoformat(), "total": float(r["total"]), "count": r["count"]} for r in rows])

    def pnl(self, request):
        from django.db.models import Sum, F
        from datetime import datetime, timedelta, timezone
        days = int(request.query_params.get("days", 30))
        cutoff = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days)
        revenue = float(Sale.objects.filter(created_at__gte=cutoff, status__in=["completed", "returned"]).aggregate(t=Sum("total"))["t"] or 0)
        cost = float(SaleItem.objects.filter(sale__created_at__gte=cutoff, sale__status__in=["completed", "returned"]).aggregate(t=Sum(F("quantity") * F("product__cost_price")))["t"] or 0)
        expenses = float(Expense.objects.filter(incurred_on__gte=cutoff.date()).aggregate(t=Sum("amount"))["t"] or 0)
        return Response({"revenue": revenue, "cogs": cost, "gross_profit": revenue - cost, "expenses": expenses,
                        "net_profit": revenue - cost - expenses})
