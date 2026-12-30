from django.db import transaction
from django.db.models import Sum, F
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters

from models import (User, Category, Supplier, Product, StockMovement, Sale, SaleItem, SaleReturn,
                     PrintService, PrintJob, PurchaseOrder, PurchaseItem, Expense, AuditLog, SystemSetting)
from serializers import (UserSerializer, CategorySerializer, SupplierSerializer, ProductSerializer,
                         StockMovementSerializer, SaleSerializer, SaleCreateSerializer, SaleReturnSerializer,
                         PrintServiceSerializer, PrintJobSerializer, PurchaseOrderSerializer, PurchaseItemSerializer,
                         ExpenseSerializer, AuditLogSerializer, SystemSettingSerializer)
from permissions import RolePermission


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

    @action(detail=False, methods=["get"])
    def low_stock(self, request):
        qs = self.get_queryset().filter(quantity__lte=F("reorder_level"))
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)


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
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        items = serializer.validated_data.pop("items")
        sale = Sale.objects.create(**serializer.validated_data)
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


class PurchaseItemViewSet(viewsets.ModelViewSet):
    queryset = PurchaseItem.objects.select_related("purchase_order", "product").all()
    serializer_class = PurchaseItemSerializer
    permission_classes = [RolePermission]


class ExpenseViewSet(viewsets.ModelViewSet):
    queryset = Expense.objects.select_related("created_by").all()
    serializer_class = ExpenseSerializer
    permission_classes = [RolePermission]
    filterset_fields = ["category"]


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related("user").all()
    serializer_class = AuditLogSerializer
    permission_classes = [RolePermission]


class SystemSettingViewSet(viewsets.ModelViewSet):
    queryset = SystemSetting.objects.all()
    serializer_class = SystemSettingSerializer
    permission_classes = [RolePermission]
