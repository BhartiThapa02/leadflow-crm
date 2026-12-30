from django.core.management.base import BaseCommand

from leads.tasks import send_reminders


class Command(BaseCommand):
    help = "Remind teams about leads that are waiting. Run it on a timer if you don't use Celery."

    def handle(self, *args, **options):
        self.stdout.write(f"{send_reminders()} reminders created.")
