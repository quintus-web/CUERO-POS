from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from products.models import Category, Product, Supplier
from sales.models import Sale
from inventory.models import StockAdjustment
from printing.models import PrintService, PrintJob
from expenses.models import Expense
from customers.models import Customer
from purchasing.models import PurchaseOrder, PurchaseItem
import uuid

User = get_user_model()

class AuthTests(TestCase):
    def setUp(self):
        User.objects.create_user(username="admin", password="pass", role="admin")
    def test_login(self):
        c = APIClient()
        r = c.post("/api/auth/token/", {"username":"admin","password":"pass"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertIn("access", r.data)

class PermissionTests(TestCase):
    def setUp(self):
        self.cashier = User.objects.create_user(username="cash", password="pass", role="manager")
        self.admin = User.objects.create_user(username="adm", password="pass", role="admin")
        self.client = APIClient()
    def test_cashier_cannot_create_product(self):
        r = self.client.post("/api/auth/token/", {"username":"cash","password":"pass"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION="Bearer "+r.data["access"])
        r = self.client.post("/api/products/", {"name":"X","sku":"X1","cost_price":1,"selling_price":2,"category":None}, format="json")
        self.assertIn(r.status_code, (400,403))

class StockAdjustmentTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="adm", password="pass", role="admin")
        self.cat = Category.objects.create(name="C")
        self.prod = Product.objects.create(name="P", sku="P1", category=self.cat, cost_price=1, selling_price=2, quantity=5, reorder_level=1)
        self.client = APIClient()
        r = self.client.post("/api/auth/token/", {"username":"adm","password":"pass"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION="Bearer "+r.data["access"])
    def test_increase(self):
        r = self.client.post("/api/stock-adjustments/", {"product":self.prod.id,"adjustment_type":"increase","quantity":3,"reason":"restock","request_id":str(uuid.uuid4())}, format="json")
        self.assertEqual(r.status_code, 201)
        self.prod.refresh_from_db()
        self.assertEqual(self.prod.quantity, 8)
        listed = self.client.get("/api/products/")
        self.assertEqual(next(p for p in listed.data["results"] if p["id"] == self.prod.id)["quantity"], 8)

    def test_decrease_updates_product_and_movement_once_on_retry(self):
        request_id = str(uuid.uuid4())
        payload = {"product": self.prod.id, "adjustment_type": "decrease", "quantity": 2,
                   "reason": "Damaged stock", "request_id": request_id}
        first = self.client.post("/api/stock-adjustments/", payload, format="json")
        retry = self.client.post("/api/stock-adjustments/", payload, format="json")
        self.assertEqual(first.status_code, 201, first.data)
        self.assertEqual(retry.status_code, 200, retry.data)
        self.prod.refresh_from_db()
        self.assertEqual(self.prod.quantity, 3)
        self.assertEqual(StockAdjustment.objects.filter(request_id=request_id).count(), 1)
        self.assertEqual(self.prod.movements.filter(reference=str(first.data["id"])).count(), 1)
        self.assertEqual(self.prod.adjustments.get(request_id=request_id).resulting_quantity, 3)

    def test_request_id_is_required_and_adjustments_are_immutable(self):
        missing_id = self.client.post("/api/stock-adjustments/", {
            "product": self.prod.id, "adjustment_type": "increase", "quantity": 1, "reason": "Count"}, format="json")
        self.assertEqual(missing_id.status_code, 400)
        created = self.client.post("/api/stock-adjustments/", {
            "product": self.prod.id, "adjustment_type": "increase", "quantity": 1,
            "reason": "Count", "request_id": str(uuid.uuid4())}, format="json")
        self.assertEqual(created.status_code, 201)
        changed = self.client.patch(f"/api/stock-adjustments/{created.data['id']}/", {"quantity": 10}, format="json")
        self.assertEqual(changed.status_code, 405)
    def test_decrease_below_zero(self):
        r = self.client.post("/api/stock-adjustments/", {"product":self.prod.id,"adjustment_type":"decrease","quantity":100,"reason":"damage"}, format="json")
        self.assertEqual(r.status_code, 400)

class DuplicateOfflineTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="c", password="pass", role="manager")
        self.cat = Category.objects.create(name="C")
        self.prod = Product.objects.create(name="P", sku="P2", category=self.cat, cost_price=1, selling_price=2, quantity=10, reorder_level=1)
        self.client = APIClient()
        r = self.client.post("/api/auth/token/", {"username":"c","password":"pass"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION="Bearer "+r.data["access"])
    def test_duplicate_offline(self):
        payload = {"offline_id":"off1","cashier":self.user.id,"subtotal":4,"discount":0,"total":4,"payment_method":"cash","cash_amount":4,"items":[{"product":self.prod.id,"quantity":2,"unit_price":2,"total":4}]}
        r1 = self.client.post("/api/sales/", payload, format="json")
        self.assertEqual(r1.status_code, 201)
        r2 = self.client.post("/api/sales/", payload, format="json")
        self.assertEqual(r2.status_code, 409)
        self.prod.refresh_from_db()
        self.assertEqual(self.prod.quantity, 8)

class CashSaleTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="c2", password="pass", role="manager")
        self.cat = Category.objects.create(name="C")
        self.prod = Product.objects.create(name="P", sku="P3", category=self.cat, cost_price=1, selling_price=2, quantity=10, reorder_level=1)
        self.client = APIClient()
        r = self.client.post("/api/auth/token/", {"username":"c2","password":"pass"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION="Bearer "+r.data["access"])
    def test_cash_sale(self):
        r = self.client.post("/api/sales/", {"cashier":self.user.id,"subtotal":4,"discount":0,"total":4,"payment_method":"cash","cash_amount":4,"items":[{"product":self.prod.id,"quantity":2,"unit_price":2,"total":4}]}, format="json")
        self.assertEqual(r.status_code, 201)
        self.prod.refresh_from_db()
        self.assertEqual(self.prod.quantity, 8)
    def test_insufficient_stock(self):
        r = self.client.post("/api/sales/", {"cashier":self.user.id,"subtotal":40,"discount":0,"total":40,"payment_method":"cash","cash_amount":40,"items":[{"product":self.prod.id,"quantity":999,"unit_price":2,"total":1998}]}, format="json")
        self.assertEqual(r.status_code, 400)
        self.prod.refresh_from_db()
        self.assertEqual(self.prod.quantity, 10)
    def test_split_payment(self):
        r = self.client.post("/api/sales/", {"cashier":self.user.id,"subtotal":4,"discount":0,"total":4,"payment_method":"split","cash_amount":2,"mpesa_amount":2,"mpesa_reference":"REF1","items":[{"product":self.prod.id,"quantity":2,"unit_price":2,"total":4}]}, format="json")
        self.assertEqual(r.status_code, 201)
    def test_mpesa_payment(self):
        r = self.client.post("/api/sales/", {"cashier":self.user.id,"subtotal":4,"discount":0,"total":4,"payment_method":"mpesa","mpesa_amount":4,"mpesa_reference":"REF2","items":[{"product":self.prod.id,"quantity":2,"unit_price":2,"total":4}]}, format="json")
        self.assertEqual(r.status_code, 201)

class PrintingTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="p", password="pass", role="manager")
        self.svc = PrintService.objects.create(service_type="bw_copy", name="BW", price_per_unit=2)
        self.client = APIClient()
        r = self.client.post("/api/auth/token/", {"username":"p","password":"pass"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION="Bearer "+r.data["access"])
    def test_print_job(self):
        r = self.client.post("/api/print-jobs/", {"service":self.svc.id,"quantity":3,"unit_price":2,"total":6}, format="json")
        self.assertEqual(r.status_code, 201)

class ExpenseTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="e", password="pass", role="manager")
        self.client = APIClient()
        r = self.client.post("/api/auth/token/", {"username":"e","password":"pass"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION="Bearer "+r.data["access"])
    def test_expense(self):
        r = self.client.post("/api/expenses/", {"category":"rent","description":"Rent","amount":1000,"incurred_on":"2026-01-01"}, format="json")
        self.assertEqual(r.status_code, 201)

class CustomerTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="cu", password="pass", role="manager")
        self.client = APIClient()
        r = self.client.post("/api/auth/token/", {"username":"cu","password":"pass"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION="Bearer "+r.data["access"])
    def test_customer(self):
        r = self.client.post("/api/customers/", {"name":"John","phone":"0700000000"}, format="json")
        self.assertEqual(r.status_code, 201)

class PurchaseTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="pu", password="pass", role="manager")
        self.cat = Category.objects.create(name="C")
        self.prod = Product.objects.create(name="P", sku="P4", category=self.cat, cost_price=1, selling_price=2, quantity=0, reorder_level=1)
        self.sup = Supplier.objects.create(name="S")
        self.client = APIClient()
        r = self.client.post("/api/auth/token/", {"username":"pu","password":"pass"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION="Bearer "+r.data["access"])
    def test_receive(self):
        po = self.client.post("/api/purchase-orders/", {"supplier":self.sup.id,"status":"draft","created_by":self.user.id,"total_cost":10}, format="json").data
        self.client.post("/api/purchase-items/", {"purchase_order":po["id"],"product":self.prod.id,"quantity":5,"unit_cost":2,"total_cost":10}, format="json")
        r = self.client.post(f"/api/purchase-orders/{po['id']}/receive/", {}, format="json")
        self.assertEqual(r.status_code, 200)
        self.prod.refresh_from_db()
        self.assertEqual(self.prod.quantity, 5)

class ReportTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="r", password="pass", role="manager")
        self.client = APIClient()
        r = self.client.post("/api/auth/token/", {"username":"r","password":"pass"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION="Bearer "+r.data["access"])
    def test_summary(self):
        r = self.client.get("/api/reports/summary/")
        self.assertEqual(r.status_code, 200)
    def test_pnl(self):
        r = self.client.get("/api/reports/pnl/")
        self.assertEqual(r.status_code, 200)
