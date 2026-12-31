from datetime import datetime, time
from decimal import Decimal

from django.test import TestCase
from django.test import RequestFactory
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from audit.models import AuditLog
from expenses.models import Expense
from inventory.models import StockMovement
from django.contrib import admin
from products.models import Category, Product
from products.admin import ProductAdmin
from sales.models import SaleItem


class ProductRegistrationAndCorrectionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="Test category")
        cls.admin = User.objects.create_user(username="api-admin", role="admin", password="safe-test-pass")
        cls.manager = User.objects.create_user(username="api-manager", role="manager", password="safe-test-pass")
        cls.cashier = User.objects.create_user(username="api-cashier", role="cashier", password="safe-test-pass")

    def client_for(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def create_payload(self, **overrides):
        return {
            "name": "Ruled exercise book",
            "category": self.category.pk,
            "cost_price": "20.00",
            "selling_price": "35.00",
            "quantity": 12,
            **overrides,
        }

    def test_blank_skus_generate_unique_readable_values_barcode_optional_and_reorder_defaults(self):
        client = self.client_for(self.admin)
        first = client.post("/api/products/", self.create_payload(), format="json")
        second = client.post("/api/products/", self.create_payload(name="Blue pen"), format="json")

        self.assertEqual(first.status_code, 201, first.data)
        self.assertEqual(second.status_code, 201, second.data)
        self.assertEqual(first.data["sku"], f"JP-{first.data['id']:06d}")
        self.assertEqual(second.data["sku"], f"JP-{second.data['id']:06d}")
        self.assertNotEqual(first.data["sku"], second.data["sku"])
        self.assertEqual(first.data["barcode"], "")
        self.assertEqual(first.data["reorder_level"], 5)
        self.assertEqual(StockMovement.objects.filter(reference=f"OPENING-{first.data['sku']}").count(), 1)

    def test_each_role_gets_expected_identity_and_product_create_access(self):
        superadmin = User.objects.create_superuser(username="root-admin", password="safe-test-pass", email="root@example.test")
        self.assertEqual(self.client_for(superadmin).get("/api/auth/me/").data["role"], "admin")
        self.assertEqual(self.client_for(self.manager).get("/api/auth/me/").data["role"], "manager")
        self.assertEqual(self.client_for(self.cashier).get("/api/auth/me/").data["role"], "cashier")
        self.assertEqual(self.client_for(self.cashier).get("/api/reports/summary/").status_code, 200)

        self.assertEqual(self.client_for(self.admin).post("/api/products/", self.create_payload(name="Admin item"), format="json").status_code, 201)
        self.assertEqual(self.client_for(self.manager).post("/api/products/", self.create_payload(name="Manager item"), format="json").status_code, 201)
        self.assertEqual(self.client_for(self.cashier).post("/api/products/", self.create_payload(name="Cashier item"), format="json").status_code, 403)

    def test_only_admin_can_edit_product_and_reason_is_required_and_audited(self):
        product = Product.objects.create(name="Pencil", sku="PENCIL-01", category=self.category,
            cost_price=Decimal("2"), selling_price=Decimal("4"), quantity=20)
        self.assertEqual(self.client_for(self.manager).patch(
            f"/api/products/{product.pk}/", {"selling_price": "5.00", "correction_reason": "fix"}, format="json").status_code, 403)
        self.assertEqual(self.client_for(self.cashier).patch(
            f"/api/products/{product.pk}/", {"selling_price": "5.00", "correction_reason": "fix"}, format="json").status_code, 403)

        admin = self.client_for(self.admin)
        missing_reason = admin.patch(f"/api/products/{product.pk}/", {"selling_price": "5.00"}, format="json")
        self.assertEqual(missing_reason.status_code, 400)
        self.assertIn("correction_reason", missing_reason.data)

        corrected = admin.patch(f"/api/products/{product.pk}/", {
            "selling_price": "5.00", "correction_reason": "Corrected shelf price"}, format="json")
        self.assertEqual(corrected.status_code, 200, corrected.data)
        product.refresh_from_db()
        self.assertEqual(product.selling_price, Decimal("5.00"))
        log = AuditLog.objects.get(action="corrected", model_name="products.Product", object_id=str(product.pk))
        self.assertEqual(log.user, self.admin)
        self.assertIsNotNone(log.created_at)
        self.assertEqual(log.details["reason"], "Corrected shelf price")
        self.assertEqual(log.details["before"]["selling_price"], "4.00")
        self.assertEqual(log.details["after"]["selling_price"], "5.00")

    def test_product_correction_cannot_change_stock_without_adjustment(self):
        product = Product.objects.create(name="Eraser", sku="ERASER-01", category=self.category,
            cost_price=Decimal("1"), selling_price=Decimal("2"), quantity=9)
        result = self.client_for(self.admin).patch(f"/api/products/{product.pk}/", {
            "quantity": 99, "correction_reason": "Attempted stock correction"}, format="json")
        self.assertEqual(result.status_code, 200, result.data)
        product.refresh_from_db()
        self.assertEqual(product.quantity, 9)

    def test_django_admin_edit_permission_is_admin_role_only(self):
        model_admin = ProductAdmin(Product, admin.site)
        request = RequestFactory().get("/admin/products/product/")
        request.user = self.admin
        self.assertTrue(model_admin.has_change_permission(request))
        request.user = self.manager
        self.assertFalse(model_admin.has_change_permission(request))


class DailyPdfReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager = User.objects.create_user(username="report-manager", role="manager", password="safe-test-pass")
        cls.cashier = User.objects.create_user(username="report-cashier", role="cashier", password="safe-test-pass")
        cls.category = Category.objects.create(name="Report category")
        cls.product = Product.objects.create(name="Report product", sku="REPORT-01", category=cls.category,
            cost_price=Decimal("10.00"), selling_price=Decimal("40.00"), quantity=100)

    def client_for(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def create_sale(self, method, total, cash, mpesa, quantity, unit_price, offline_id):
        payload = {
            "cashier": self.manager.pk,
            "offline_id": offline_id,
            "subtotal": str(total), "discount": "0.00", "total": str(total),
            "payment_method": method, "cash_amount": str(cash), "mpesa_amount": str(mpesa),
            "mpesa_reference": "MPR-1" if mpesa else "",
            "items": [{"product": self.product.pk, "quantity": quantity,
                       "unit_price": str(unit_price), "total": str(Decimal(quantity) * Decimal(unit_price))}],
        }
        response = self.client_for(self.manager).post("/api/sales/", payload, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        sale_id = response.data["id"]
        sale_day = timezone.localdate()
        created_at = timezone.make_aware(datetime.combine(sale_day, time(12, 0)))
        from sales.models import Sale
        Sale.objects.filter(pk=sale_id).update(created_at=created_at)
        return sale_id, sale_day

    def test_pdf_totals_cash_mpesa_split_revenue_cogs_and_expenses(self):
        self.create_sale("cash", 100, 100, 0, 2, 50, "report-cash-1")
        self.create_sale("mpesa", 50, 0, 50, 1, 50, "report-mpesa-1")
        self.create_sale("split", 80, 30, 50, 2, 40, "report-split-1")
        self.product.cost_price = Decimal("99.00")
        self.product.save(update_fields=["cost_price"])
        Expense.objects.create(category="rent", description="Daily rent", amount=Decimal("20.00"),
            incurred_on=timezone.localdate(), created_by=self.manager)

        from api.views import daily_report_totals
        values = daily_report_totals(timezone.localdate())
        self.assertEqual(values["transactions"], 3)
        self.assertEqual(values["revenue"], Decimal("230.00"))
        self.assertEqual(values["cash"], Decimal("130.00"))
        self.assertEqual(values["mpesa"], Decimal("100.00"))
        self.assertEqual(values["cogs"], Decimal("50.00"))
        self.assertEqual(values["gross_profit"], Decimal("180.00"))
        self.assertEqual(values["expenses"], Decimal("20.00"))

        response = self.client_for(self.manager).get(
            f"/api/reports/daily-pdf/?date={timezone.localdate().isoformat()}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertIn(b"Sales revenue: KES 230.00", response.content)
        self.assertIn(b"Cash collected: KES 130.00", response.content)
        self.assertIn(b"M-Pesa collected: KES 100.00", response.content)
        self.assertIn(b"Cost of goods sold: KES 50.00", response.content)
        self.assertIn(b"Gross profit: KES 180.00", response.content)
        self.assertIn(b"Expenses: KES 20.00", response.content)

    def test_daily_pdf_is_not_available_to_cashier(self):
        response = self.client_for(self.cashier).get("/api/reports/daily-pdf/")
        self.assertEqual(response.status_code, 403)

    def test_sale_payment_validation_prevents_split_double_count_mismatch(self):
        payload = {
            "cashier": self.manager.pk, "subtotal": "80.00", "discount": "0.00", "total": "80.00",
            "payment_method": "split", "cash_amount": "30.00", "mpesa_amount": "40.00",
            "items": [{"product": self.product.pk, "quantity": 1, "unit_price": "80.00", "total": "80.00"}],
        }
        response = self.client_for(self.manager).post("/api/sales/", payload, format="json")
        self.assertEqual(response.status_code, 400)

    def test_admin_sale_correction_keeps_tender_sum_and_sales_cannot_be_deleted(self):
        sale_id, _ = self.create_sale("cash", 100, 100, 0, 2, 50, "report-admin-correction")
        admin = User.objects.create_user(username="report-admin", role="admin", password="safe-test-pass")
        client = self.client_for(admin)
        bad = client.patch(f"/api/sales/{sale_id}/", {
            "total": "120.00", "cash_amount": "100.00", "correction_reason": "Incorrect total"}, format="json")
        self.assertEqual(bad.status_code, 400)
        good = client.patch(f"/api/sales/{sale_id}/", {
            "total": "120.00", "cash_amount": "120.00", "correction_reason": "Corrected cash total"}, format="json")
        self.assertEqual(good.status_code, 200, good.data)
        deleted = client.delete(f"/api/sales/{sale_id}/")
        self.assertEqual(deleted.status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 98)

    def test_daily_report_command_persists_idempotently(self):
        from reports.models import DailyPdfReport
        day = timezone.localdate()
        call_command("generate_daily_report", date=day.isoformat(), verbosity=0)
        first = DailyPdfReport.objects.get(report_date=day)
        self.assertTrue(bytes(first.pdf).startswith(b"%PDF-1.4"))
        call_command("generate_daily_report", date=day.isoformat(), verbosity=0)
        self.assertEqual(DailyPdfReport.objects.filter(report_date=day).count(), 1)
