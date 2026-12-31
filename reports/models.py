from django.db import models


class DailyPdfReport(models.Model):
    report_date = models.DateField(unique=True)
    pdf = models.BinaryField()
    generated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-report_date"]

    def __str__(self):
        return f"Daily report {self.report_date}"

# Create your models here.
