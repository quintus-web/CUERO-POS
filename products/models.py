from django.db import models
from django.conf import settings
from uuid import uuid4


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Supplier(models.Model):
    name = models.CharField(max_length=150)
    contact_person = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Product(models.Model):
    UNIT_CHOICES = [("pcs", "Pieces"), ("ream", "Ream"), ("box", "Box"), ("kg", "Kg"), ("litre", "Litre")]
    name = models.CharField(max_length=200)
    sku = models.CharField(max_length=50, unique=True, blank=True)
    barcode = models.CharField(max_length=50, blank=True, db_index=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True, related_name="products")
    cost_price = models.DecimalField(max_digits=12, decimal_places=2)
    selling_price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.IntegerField(default=0)
    reorder_level = models.IntegerField(default=5)
    unit = models.CharField(max_length=20, choices=UNIT_CHOICES, default="pcs")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if self.sku:
            return super().save(*args, **kwargs)

        # First reserve a distinct row key, then derive the readable SKU from
        # that key. This avoids collisions when two products are created at once.
        if self.pk:
            prefix = f"JP-{self.pk:06d}"
            candidate = prefix
            suffix = 1
            while Product.objects.exclude(pk=self.pk).filter(sku=candidate).exists():
                suffix += 1
                candidate = f"{prefix}-{suffix}"
            self.sku = candidate
            return super().save(*args, **kwargs)

        self.sku = f"JP-PENDING-{uuid4().hex}"
        super().save(*args, **kwargs)
        self.sku = f"JP-{self.pk:06d}"
        suffix = 1
        while Product.objects.exclude(pk=self.pk).filter(sku=self.sku).exists():
            suffix += 1
            self.sku = f"JP-{self.pk:06d}-{suffix}"
        super().save(update_fields=["sku"])
