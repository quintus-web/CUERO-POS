from django.db import models
from django.conf import settings


class Expense(models.Model):
    CATEGORIES = [("rent", "Rent"), ("utilities", "Utilities"), ("salaries", "Salaries"), ("supplies", "Supplies"), ("other", "Other")]
    category = models.CharField(max_length=20, choices=CATEGORIES)
    description = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    incurred_on = models.DateField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-incurred_on"]
