from django.core.management.base import BaseCommand, CommandError

from ai import gemini
from ai.knowledge import embed_fact
from ai.models import CompanyFact


class Command(BaseCommand):
    help = "Embed facts that were saved while Gemini was off. Use --all after changing the model."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true")

    def handle(self, *args, **options):
        if not gemini.is_on():
            raise CommandError("Add GEMINI_API_KEY to .env first.")
        if options["all"]:
            CompanyFact.objects.update(embedding=None)
        for pk in CompanyFact.objects.filter(embedding__isnull=True).values_list("pk", flat=True):
            embed_fact(pk)
        left = CompanyFact.objects.filter(embedding__isnull=True).count()
        self.stdout.write(f"Done. {left} facts could not be embedded.")
