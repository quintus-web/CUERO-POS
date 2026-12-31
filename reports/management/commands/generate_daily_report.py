from datetime import date
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from reports.models import DailyPdfReport


class Command(BaseCommand):
    help = "Generate and persist the daily Jirani Pay PDF report."

    def add_arguments(self, parser):
        parser.add_argument("--date", dest="report_date", help="Report date in YYYY-MM-DD format; defaults to Africa/Nairobi today.")

    def handle(self, *args, **options):
        raw_date = options.get("report_date")
        try:
            report_date = date.fromisoformat(raw_date) if raw_date else timezone.localdate()
        except ValueError as exc:
            raise CommandError("--date must use YYYY-MM-DD.") from exc

        from api.views import build_daily_pdf
        artifact, created = DailyPdfReport.objects.update_or_create(
            report_date=report_date,
            defaults={"pdf": build_daily_pdf(report_date)},
        )
        state = "created" if created else "refreshed"
        self.stdout.write(self.style.SUCCESS(f"Daily PDF {state} for {artifact.report_date}."))
