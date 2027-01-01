from django.db import transaction
from django.db.models import Sum, F
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters
from rest_framework.exceptions import ValidationError
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.db import IntegrityError
from uuid import UUID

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


class CurrentUserView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = UserSerializer(request.user).data
        if request.user.is_superuser:
            data["role"] = "admin"
        return Response(data)


class AuditedModelViewSet(viewsets.ModelViewSet):
    """Create records are logged; edits require a reason and append a before/after audit entry."""
    permission_classes = [RolePermission]

    def perform_create(self, serializer):
        obj = serializer.save()
        AuditLog.objects.create(user=self.request.user, action="created",
            model_name=obj._meta.label, object_id=str(obj.pk),
            details={"after": self._audit_data(obj)})

    def perform_update(self, serializer):
        reason = str(self.request.data.get("correction_reason", "")).strip()
        if not reason:
            raise ValidationError({"correction_reason": "A correction reason is required."})
        obj = serializer.instance
        before = self._audit_data(obj)
        serializer.save()
        AuditLog.objects.create(user=self.request.user, action="corrected",
            model_name=obj._meta.label, object_id=str(obj.pk),
            details={"reason": reason, "before": before, "after": self._audit_data(obj)})

    def perform_destroy(self, instance):
        AuditLog.objects.create(user=self.request.user, action="deleted",
            model_name=instance._meta.label, object_id=str(instance.pk),
            details={"record": self._audit_data(instance)})
        super().perform_destroy(instance)

    @staticmethod
    def _audit_data(obj):
        from django.forms.models import model_to_dict
        from django.core.serializers.json import DjangoJSONEncoder
        import json
        return json.loads(json.dumps(model_to_dict(obj), cls=DjangoJSONEncoder))


class UserViewSet(AuditedModelViewSet):
    queryset = User.objects.all().order_by("username")
    serializer_class = UserSerializer
    permission_classes = [RolePermission]
    filterset_fields = ["role", "is_active"]


class CategoryViewSet(AuditedModelViewSet):
    queryset = Category.objects.all().order_by("name")
    serializer_class = CategorySerializer
    permission_classes = [RolePermission]
    filterset_fields = ["name"]


class SupplierViewSet(AuditedModelViewSet):
    queryset = Supplier.objects.all().order_by("name")
    serializer_class = SupplierSerializer
    permission_classes = [RolePermission]


class ProductViewSet(AuditedModelViewSet):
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
        AuditLog.objects.create(user=self.request.user, action="created",
            model_name=product._meta.label, object_id=str(product.pk),
            details={"after": self._audit_data(product)})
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


class SaleViewSet(AuditedModelViewSet):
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

    def perform_destroy(self, instance):
        raise ValidationError("Sales are retained for audit and cannot be deleted.")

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
                                    quantity=qty, unit_price=item["unit_price"],
                                    unit_cost=product.cost_price, total=item["total"])
            product.quantity -= qty
            product.save()
            StockMovement.objects.create(product=product, movement_type="out", quantity=qty,
                                         reference=str(sale.transaction_id), created_by=sale.cashier,
                                         note="Sale")
        AuditLog.objects.create(user=request.user, action="created", model_name=sale._meta.label,
            object_id=str(sale.pk), details={"after": self._audit_data(sale), "offline_id": sale.offline_id})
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
        AuditLog.objects.create(user=request.user, action="returned", model_name=sale._meta.label,
            object_id=str(sale.pk), details={"reason": reason, "refund_amount": str(amount)})
        return Response(SaleReturnSerializer(ret).data, status=status.HTTP_201_CREATED)


class SaleReturnViewSet(AuditedModelViewSet):
    queryset = SaleReturn.objects.select_related("sale", "created_by").all()
    serializer_class = SaleReturnSerializer
    permission_classes = [RolePermission]


class PrintServiceViewSet(AuditedModelViewSet):
    queryset = PrintService.objects.all().order_by("name")
    serializer_class = PrintServiceSerializer
    permission_classes = [RolePermission]


class PrintJobViewSet(AuditedModelViewSet):
    queryset = PrintJob.objects.select_related("service", "cashier", "sale").all()
    serializer_class = PrintJobSerializer
    permission_classes = [RolePermission]
    filterset_fields = ["service"]

    def perform_create(self, serializer):
        obj = serializer.save(cashier=self.request.user)
        AuditLog.objects.create(user=self.request.user, action="created", model_name=obj._meta.label,
            object_id=str(obj.pk), details={"after": self._audit_data(obj)})


class PurchaseOrderViewSet(AuditedModelViewSet):
    queryset = PurchaseOrder.objects.select_related("supplier", "created_by").all()
    serializer_class = PurchaseOrderSerializer
    permission_classes = [RolePermission]
    filterset_fields = ["supplier", "status"]

    def perform_destroy(self, instance):
        if instance.status == "received":
            raise ValidationError("Received purchase orders cannot be deleted because stock was received.")
        super().perform_destroy(instance)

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
            AuditLog.objects.create(user=request.user, action="received", model_name=po._meta.label,
                object_id=str(po.pk), details={"stock_received": True})
        return Response(PurchaseOrderSerializer(po).data)


class PurchaseItemViewSet(AuditedModelViewSet):
    queryset = PurchaseItem.objects.select_related("purchase_order", "product").all()
    serializer_class = PurchaseItemSerializer
    permission_classes = [RolePermission]

    def perform_destroy(self, instance):
        if instance.purchase_order.status != "draft":
            raise ValidationError("Items on a received or cancelled purchase cannot be deleted.")
        super().perform_destroy(instance)


class ExpenseViewSet(AuditedModelViewSet):
    queryset = Expense.objects.select_related("created_by").all()
    serializer_class = ExpenseSerializer
    permission_classes = [RolePermission]
    filterset_fields = ["category"]

    def perform_create(self, serializer):
        obj = serializer.save(created_by=self.request.user)
        AuditLog.objects.create(user=self.request.user, action="created", model_name=obj._meta.label,
            object_id=str(obj.pk), details={"after": self._audit_data(obj)})


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related("user").all()
    serializer_class = AuditLogSerializer
    permission_classes = [RolePermission]


class CustomerViewSet(AuditedModelViewSet):
    queryset = Customer.objects.all().order_by("name")
    serializer_class = CustomerSerializer
    permission_classes = [RolePermission]
    filterset_fields = []


class StockAdjustmentViewSet(AuditedModelViewSet):
    queryset = StockAdjustment.objects.select_related("product", "adjusted_by").all()
    serializer_class = StockAdjustmentSerializer
    permission_classes = [RolePermission]
    filterset_fields = ["product", "adjustment_type"]
    http_method_names = ["get", "post", "head", "options"]

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        data = request.data
        try:
            request_id = UUID(str(data.get("request_id", "")))
        except (TypeError, ValueError, AttributeError):
            return Response({"request_id": "A valid request UUID is required."}, status=400)
        try:
            qty = int(data.get("quantity"))
            product_id = int(data.get("product"))
        except (TypeError, ValueError):
            return Response({"detail": "A product and whole-number quantity are required."}, status=400)
        adj_type = data.get("adjustment_type")
        reason = str(data.get("reason", "")).strip()
        if qty <= 0:
            return Response({"detail": "quantity must be positive"}, status=400)
        if adj_type not in dict(StockAdjustment.ADJUSTMENT_TYPES):
            return Response({"adjustment_type": "Choose increase or decrease."}, status=400)
        if not reason or len(reason) > 200:
            return Response({"reason": "A reason of 1 to 200 characters is required."}, status=400)

        existing = StockAdjustment.objects.filter(request_id=request_id).first()
        if existing:
            return Response(StockAdjustmentSerializer(existing).data, status=200)
        try:
            product = Product.objects.select_for_update().get(pk=product_id)
        except Product.DoesNotExist:
            return Response({"product": "Product not found."}, status=404)

        # Recheck after taking the product lock so a retry can never apply twice.
        existing = StockAdjustment.objects.filter(request_id=request_id).first()
        if existing:
            return Response(StockAdjustmentSerializer(existing).data, status=200)
        prev = product.quantity
        if adj_type == "increase":
            new_qty = prev + qty
        else:
            new_qty = prev - qty
            if new_qty < 0:
                return Response({"detail": "Cannot reduce below zero"}, status=400)
        product.quantity = new_qty
        product.save()
        try:
            with transaction.atomic():
                adj = StockAdjustment.objects.create(product=product, adjustment_type=adj_type, quantity=qty, reason=reason,
                    previous_quantity=prev, resulting_quantity=new_qty, adjusted_by=request.user, request_id=request_id)
        except IntegrityError:
            existing = StockAdjustment.objects.filter(request_id=request_id).first()
            if existing:
                transaction.set_rollback(True)
                return Response(StockAdjustmentSerializer(existing).data, status=200)
            raise
        StockMovement.objects.create(product=product, movement_type="adjustment", quantity=qty if adj_type=="increase" else -qty,
                                     reference=str(adj.id), created_by=request.user, note=reason)
        AuditLog.objects.create(user=request.user, action="stock_adjusted", model_name=adj._meta.label,
            object_id=str(adj.pk), details={"product": product.name, "quantity": qty,
                "adjustment_type": adj_type, "reason": reason, "previous": prev, "resulting": new_qty})
        return Response(StockAdjustmentSerializer(adj).data, status=201)


class SystemSettingViewSet(AuditedModelViewSet):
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
        from django.db.models.functions import Coalesce
        cost = float(SaleItem.objects.filter(sale__created_at__gte=cutoff, sale__status__in=["completed", "returned"]).aggregate(t=Sum(F("quantity") * Coalesce(F("unit_cost"), F("product__cost_price"))))["t"] or 0)
        expenses = float(Expense.objects.filter(incurred_on__gte=cutoff.date()).aggregate(t=Sum("amount"))["t"] or 0)
        return Response({"revenue": revenue, "cogs": cost, "gross_profit": revenue - cost, "expenses": expenses,
                        "net_profit": revenue - cost - expenses})

    def daily_pdf(self, request):
        from datetime import date, datetime, time, timedelta
        from django.http import HttpResponse
        from django.utils import timezone as django_timezone
        from reports.models import DailyPdfReport

        raw_date = request.query_params.get("date")
        try:
            day = date.fromisoformat(raw_date) if raw_date else django_timezone.localdate()
        except ValueError:
            return Response({"date": "Use YYYY-MM-DD."}, status=400)

        content = build_daily_pdf(day)
        DailyPdfReport.objects.update_or_create(report_date=day, defaults={"pdf": content})
        response = HttpResponse(content, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="jirani-pay-daily-{day.isoformat()}.pdf"'
        return response


def daily_report_totals(day):
    from datetime import datetime, time, timedelta
    from decimal import Decimal
    from django.db.models import Sum, F, Count
    from django.db.models.functions import Coalesce
    from django.utils import timezone as django_timezone

    start = django_timezone.make_aware(datetime.combine(day, time.min))
    end = start + timedelta(days=1)
    sales = Sale.objects.filter(created_at__gte=start, created_at__lt=end, status="completed")
    totals = sales.aggregate(
        revenue=Sum("total"), cash=Sum("cash_amount"), mpesa=Sum("mpesa_amount"),
        transactions=Count("id"),
    )
    cogs = SaleItem.objects.filter(sale__in=sales).aggregate(
        value=Sum(F("quantity") * Coalesce(F("unit_cost"), F("product__cost_price"))))["value"] or Decimal("0")
    revenue = totals["revenue"] or Decimal("0")
    expenses = Expense.objects.filter(incurred_on=day).aggregate(value=Sum("amount"))["value"] or Decimal("0")
    return {
        "transactions": totals["transactions"] or 0,
        "revenue": revenue,
        "cash": totals["cash"] or Decimal("0"),
        "mpesa": totals["mpesa"] or Decimal("0"),
        "cogs": cogs,
        "gross_profit": revenue - cogs,
        "expenses": expenses,
        "net_profit": revenue - cogs - expenses,
    }


def build_daily_pdf(day):
    data = daily_report_totals(day)
    values = [
        "JIRANI PAY - DAILY BUSINESS REPORT", f"Date: {day.isoformat()}", "Currency: KES", "",
        f"Completed transactions: {data['transactions']}",
        f"Sales revenue: KES {data['revenue']:,.2f}",
        f"Cash collected: KES {data['cash']:,.2f}",
        f"M-Pesa collected: KES {data['mpesa']:,.2f}",
        f"Cost of goods sold: KES {data['cogs']:,.2f}",
        f"Gross profit: KES {data['gross_profit']:,.2f}",
        f"Expenses: KES {data['expenses']:,.2f}",
        f"Estimated net profit: KES {data['net_profit']:,.2f}",
    ]
    return _simple_pdf(values)


def _simple_pdf(lines):
    """Build a small one-page PDF without adding a runtime PDF dependency."""
    def literal(value):
        safe = value.encode("ascii", "replace").decode("ascii")
        return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    commands = ["BT", "/F1 12 Tf", "50 790 Td"]
    for index, line in enumerate(lines):
        if index:
            commands.append("0 -24 Td")
        commands.append(f"({literal(line)}) Tj")
    commands.append("ET")
    stream = "\n".join(commands).encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{number} 0 obj\n".encode("ascii") + body + b"\nendobj\n")
    xref = len(output)
    output.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("ascii"))
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode("ascii"))
    return bytes(output)
