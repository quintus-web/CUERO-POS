from django.db import models
from products.models import Product
from django.conf import settings


class StockMovement(models.Model):
    MOVEMENT_TYPES = [("in", "Stock In"), ("out", "Stock Out"), ("adjustment", "Adjustment"), ("return", "Return")]
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="movements")
    movement_type = models.CharField(max_length=20, choices=MOVEMENT_TYPES)
    quantity = models.IntegerField()
    reference = models.CharField(max_length=100, blank=True)
    note = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
