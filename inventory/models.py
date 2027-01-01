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


class StockAdjustment(models.Model):
    ADJUSTMENT_TYPES = [("increase", "Increase"), ("decrease", "Decrease")]
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="adjustments")
    adjustment_type = models.CharField(max_length=10, choices=ADJUSTMENT_TYPES)
    quantity = models.IntegerField()
    reason = models.CharField(max_length=200)
    previous_quantity = models.IntegerField()
    resulting_quantity = models.IntegerField()
    adjusted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    request_id = models.UUIDField(unique=True, null=True, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
