from django.db import models
from django.conf import settings


class PrintService(models.Model):
    SERVICE_TYPES = [("bw_copy", "B&W Photocopy"), ("color_copy", "Colour Photocopy"),
                     ("a4_print", "A4 Print"), ("a3_print", "A3 Print"), ("scan", "Scan"),
                     ("binding", "Binding"), ("lamination", "Lamination"), ("typing", "Typing")]
    service_type = models.CharField(max_length=20, choices=SERVICE_TYPES, unique=True)
    name = models.CharField(max_length=100)
    price_per_unit = models.DecimalField(max_digits=12, decimal_places=2)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class PrintJob(models.Model):
    service = models.ForeignKey(PrintService, on_delete=models.PROTECT)
    quantity = models.IntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    cashier = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    sale = models.ForeignKey("sales.Sale", on_delete=models.SET_NULL, null=True, blank=True, related_name="print_jobs")
    created_at = models.DateTimeField(auto_now_add=True)
