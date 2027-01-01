from rest_framework import serializers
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


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = "__all__"


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "role", "phone", "email", "is_active", "is_staff"]
        read_only_fields = ["id"]


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = "__all__"


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = "__all__"


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)

    class Meta:
        model = Product
        fields = "__all__"
        extra_kwargs = {
            "sku": {"required": False, "allow_blank": True},
            "barcode": {"required": False, "allow_blank": True},
            "quantity": {"required": True},
            "reorder_level": {"required": False},
        }

    def get_fields(self):
        fields = super().get_fields()
        if self.instance is not None:
            fields["quantity"].read_only = True
        return fields

    def validate_quantity(self, value):
        if value < 0:
            raise serializers.ValidationError("Opening stock cannot be negative.")
        return value

    def validate_reorder_level(self, value):
        if value < 0:
            raise serializers.ValidationError("Reorder level cannot be negative.")
        return value

    def validate(self, attrs):
        for field in ("cost_price", "selling_price"):
            value = attrs.get(field, getattr(self.instance, field, None))
            if value is not None and value < 0:
                raise serializers.ValidationError({field: "Price cannot be negative."})
        return attrs


class StockMovementSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    created_by_name = serializers.CharField(source="created_by.username", read_only=True)

    class Meta:
        model = StockMovement
        fields = "__all__"


class StockAdjustmentSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    adjusted_by_name = serializers.CharField(source="adjusted_by.username", read_only=True)

    class Meta:
        model = StockAdjustment
        fields = "__all__"
        read_only_fields = ["request_id"]


class SaleItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)

    class Meta:
        model = SaleItem
        fields = ["id", "product", "product_name", "quantity", "unit_price", "unit_cost", "total"]
        read_only_fields = ["unit_cost"]


class SaleSerializer(serializers.ModelSerializer):
    items = SaleItemSerializer(many=True, read_only=True)
    cashier_name = serializers.CharField(source="cashier.username", read_only=True)

    class Meta:
        model = Sale
        fields = "__all__"

    def get_fields(self):
        fields = super().get_fields()
        fields["status"].read_only = True
        return fields

    def validate(self, attrs):
        return validate_sale_tender(attrs, self.instance)


class SaleCreateSerializer(serializers.ModelSerializer):
    items = SaleItemSerializer(many=True)

    class Meta:
        model = Sale
        fields = ["id", "offline_id", "cashier", "customer_name", "customer_phone", "subtotal", "discount",
                  "total", "payment_method", "cash_amount", "mpesa_amount", "mpesa_reference", "is_synced", "items"]

    def validate(self, attrs):
        return validate_sale_tender(attrs)

    def create(self, validated_data):
        items_data = validated_data.pop("items")
        sale = Sale.objects.create(**validated_data)
        for item in items_data:
            item.setdefault("unit_cost", item["product"].cost_price)
            SaleItem.objects.create(sale=sale, **item)
        return sale


def validate_sale_tender(attrs, instance=None):
    total = attrs.get("total", getattr(instance, "total", 0))
    cash = attrs.get("cash_amount", getattr(instance, "cash_amount", 0))
    mpesa = attrs.get("mpesa_amount", getattr(instance, "mpesa_amount", 0))
    method = attrs.get("payment_method", getattr(instance, "payment_method", ""))
    if total < 0 or cash < 0 or mpesa < 0:
        raise serializers.ValidationError("Sale and payment amounts cannot be negative.")
    if cash + mpesa != total:
        raise serializers.ValidationError({"payment": "Cash and M-Pesa amounts must add up to the sale total."})
    if method == "cash" and (cash != total or mpesa != 0):
        raise serializers.ValidationError({"payment": "A cash sale must be fully paid in cash."})
    if method == "mpesa" and (mpesa != total or cash != 0):
        raise serializers.ValidationError({"payment": "An M-Pesa sale must be fully paid by M-Pesa."})
    if method == "split" and (cash <= 0 or mpesa <= 0):
        raise serializers.ValidationError({"payment": "A split sale must include cash and M-Pesa amounts."})
    return attrs


class SaleReturnSerializer(serializers.ModelSerializer):
    class Meta:
        model = SaleReturn
        fields = "__all__"


class PrintServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrintService
        fields = "__all__"


class PrintJobSerializer(serializers.ModelSerializer):
    service_name = serializers.CharField(source="service.name", read_only=True)
    cashier_name = serializers.CharField(source="cashier.username", read_only=True)
    cashier = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = PrintJob
        fields = "__all__"


class PurchaseOrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseOrder
        fields = "__all__"

    def get_fields(self):
        fields = super().get_fields()
        if self.instance is not None:
            fields["status"].read_only = True
            fields["total_cost"].read_only = True
            fields["received_at"].read_only = True
        return fields


class PurchaseItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseItem
        fields = "__all__"

    def validate(self, attrs):
        po = attrs.get("purchase_order", getattr(self.instance, "purchase_order", None))
        if po and po.status != "draft":
            raise serializers.ValidationError("Items on a received or cancelled purchase cannot be changed.")
        return attrs


class ExpenseSerializer(serializers.ModelSerializer):
    created_by = serializers.PrimaryKeyRelatedField(read_only=True)
    created_by_name = serializers.CharField(source="created_by.username", read_only=True)

    class Meta:
        model = Expense
        fields = "__all__"


class AuditLogSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = AuditLog
        fields = "__all__"


class SystemSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemSetting
        fields = "__all__"
