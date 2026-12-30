from django.core.management.base import BaseCommand, CommandError

from ai import gemini
from ai.quality import run_quality_check


class Command(BaseCommand):
    help = "Read 30 sample enquiries and report accuracy, speed and cost."

    def add_arguments(self, parser):
        parser.add_argument("--reader", choices=["gemini", "rules"], default="gemini")
        parser.add_argument(
            "--pause", type=float, default=5, help="Seconds between Gemini calls (free tier limits)"
        )

    def handle(self, *args, reader, pause, **options):
        use_gemini = reader == "gemini"
        if use_gemini and not gemini.is_on():
            raise CommandError("Add GEMINI_API_KEY to .env first, or use --reader rules.")

        def progress(done, total):
            self.stdout.write(f"\r{done}/{total}", ending="")
            self.stdout.flush()

        try:
            run = run_quality_check(use_gemini, pause if use_gemini else 0, progress)
        except gemini.AIUnavailable as error:
            raise CommandError(str(error)) from error
        self.stdout.write(f"\n\nReader: {run.reader}")
        for field, percent in run.accuracy.items():
            self.stdout.write(f"  {field:<8} {percent}% correct")
        self.stdout.write(f"  failed   {run.failed} of {run.samples}")
        self.stdout.write(f"  speed    {run.average_ms} ms on average")
        self.stdout.write(f"  cost     ${run.cost_per_1000} per 1,000 enquiries at the paid price")
