from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = [("admin", "Admin"), ("manager", "Manager"), ("cashier", "Cashier")]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="cashier")
    phone = models.CharField(max_length=20, blank=True)
    is_active_staff = models.BooleanField(default=True)

    def is_admin(self):
        return self.role == "admin" or self.is_superuser

    def is_manager(self):
        return self.role in ("admin", "manager") or self.is_superuser
