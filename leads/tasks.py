import logging
from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.db.models import DurationField, ExpressionWrapper, F, Q
from django.db.models.functions import Now
from django.utils import timezone

from .models import Lead, Reminder

logger = logging.getLogger(__name__)


@shared_task
def read_new_lead(lead_id):
    """Ask the AI to read a new enquiry and draft a reply."""
    from ai.reader import read_lead
    from ai.writer import draft_reply

    lead = Lead.objects.select_related("company").filter(pk=lead_id).first()
    if lead is None:
        return  # Deleted before the job started.
    read_lead(lead)
    draft_reply(lead)


@shared_task
def send_reminders():
    """Remind the team about late follow-ups and new leads nobody answered.

    Each lead is reminded once for each follow-up date, not on every run.
    """
    now = timezone.now()
    late_follow_up = Q(follow_up_at__lte=now) & (
        Q(reminded_at__isnull=True) | Q(reminded_at__lt=F("follow_up_at"))
    )
    waited_too_long = Q(
        status=Lead.Status.NEW,
        reminded_at__isnull=True,
        follow_up_at__isnull=True,
        created_at__lte=Now()
        - ExpressionWrapper(
            F("company__reply_within_hours") * timedelta(hours=1), output_field=DurationField()
        ),
    )
    leads = (
        Lead.objects.filter(status__in=Lead.OPEN)
        .filter(late_follow_up | waited_too_long)
        .select_related("company", "owner")
    )
    count = 0
    for lead in leads:
        if lead.follow_up_at:
            text = f"Follow up with {lead.name}: the date you set has passed."
        else:
            hours = int((now - lead.created_at).total_seconds() // 3600)
            text = f"{lead.name} has waited {hours} hours and nobody has replied."
        for user in people_to_remind(lead):
            Reminder.objects.create(user=user, lead=lead, text=text[:200])
            count += 1
            if settings.EMAIL_IS_CONNECTED and not lead.company.is_demo:
                try:
                    send_mail("LeadFlow reminder", text, settings.DEFAULT_FROM_EMAIL, [user.email])
                except Exception:
                    logger.exception("Could not email a reminder for lead %s", lead.pk)
        Lead.objects.filter(pk=lead.pk).update(reminded_at=now)
    return count


def people_to_remind(lead):
    """The owner, or every manager when the lead has no owner."""
    if lead.owner and lead.owner.is_active:
        return [lead.owner]
    return list(lead.company.users.filter(role="manager", is_active=True))