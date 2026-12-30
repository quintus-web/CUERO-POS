from django.test import TestCase
from django.contrib.auth import get_user_model
from products.models import Category, Product
from sales.models import Sale, SaleItem
from rest_framework.test import APIClient

User = get_user_model()

class SaleStockTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="c1", password="pass", role="cashier")
        self.cat = Category.objects.create(name="Books")
        self.prod = Product.objects.create(name="Pen", sku="PEN1", category=self.cat, cost_price=5, selling_price=10, quantity=10, reorder_level=2)
        self.client = APIClient()
        r = self.client.post("/api/auth/token/", {"username":"c1","password":"pass"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + r.data["access"])

    def test_sale_reduces_stock(self):
        r = self.client.post("/api/sales/", {"cashier": self.user.id, "subtotal":20, "discount":0, "total":20, "payment_method":"cash", "cash_amount":20, "items":[{"product":self.prod.id,"quantity":2,"unit_price":10,"total":20}]}, format="json")
        self.assertEqual(r.status_code, 201)
        self.prod.refresh_from_db()
        self.assertEqual(self.prod.quantity, 8)

    def test_insufficient_stock(self):
        r = self.client.post("/api/sales/", {"cashier": self.user.id, "subtotal":200, "discount":0, "total":200, "payment_method":"cash", "cash_amount":200, "items":[{"product":self.prod.id,"quantity":999,"unit_price":10,"total":9990}]}, format="json")
        self.assertEqual(r.status_code, 400)
        self.prod.refresh_from_db()
        self.assertEqual(self.prod.quantity, 10)
