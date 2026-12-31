from django.core.management.base import BaseCommand
from products.models import Category, Supplier, Product
from printing.models import PrintService
from accounts.models import User
from core.models import SystemSetting


class Command(BaseCommand):
    help = "Seed default data"

    def handle(self, *args, **options):
        cats = ["Exercise Books", "Pens & Pencils", "Paper & Files", "Books & Novels",
                "Printing & Photocopying", "Art & Craft", "Office Stationery", "School Supplies", "Other"]
        for c in cats:
            Category.objects.get_or_create(name=c)
        sup, _ = Supplier.objects.get_or_create(name="Booksource Distributors", defaults={"phone": "0700000000"})
        # default user
        if not User.objects.filter(username="manager").exists():
            User.objects.create_user(username="manager", password="manager123", role="manager", email="manager@jirani.co.ke")
        if not User.objects.filter(username="cashier").exists():
            User.objects.create_user(username="cashier", password="cashier123", role="cashier", email="cashier@jirani.co.ke")
        # print services
        services = [("bw_copy", "Black & White Photocopy", 2.00), ("color_copy", "Colour Photocopy", 10.00),
                    ("a4_print", "A4 Print", 5.00), ("a3_print", "A3 Print", 15.00), ("scan", "Scan", 10.00),
                    ("binding", "Binding", 30.00), ("lamination", "Lamination", 25.00), ("typing", "Typing", 20.00)]
        for code, name, price in services:
            PrintService.objects.get_or_create(service_type=code, defaults={"name": name, "price_per_unit": price})
        SystemSetting.objects.get_or_create(key="shop_name", defaults={"value": "Jirani Pay Bookshop"})
        SystemSetting.objects.get_or_create(key="currency", defaults={"value": "KES"})
        SystemSetting.objects.get_or_create(key="tax_rate", defaults={"value": "0.00"})
        self.stdout.write(self.style.SUCCESS("Seeded default data"))
