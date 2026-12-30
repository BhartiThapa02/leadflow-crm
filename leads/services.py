"""Actions that change a lead. Views, admin and jobs all use these, so the rules live once."""

import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from .models import Lead, Reply, StatusChange

logger = logging.getLogger(__name__)


@transaction.atomic
def change_status(lead, new_status, user):
    """Move a lead and write the move in its history."""
    lead = Lead.objects.select_for_update().get(pk=lead.pk)
    if lead.status == new_status:
        return lead
    StatusChange.objects.create(
        lead=lead, old_status=lead.status, new_status=new_status, changed_by=user
    )
    if lead.status == Lead.Status.NEW and lead.first_contacted_at is None:
        lead.first_contacted_at = timezone.now()
    lead.status = new_status
    lead.save(update_fields=["status", "first_contacted_at", "updated_at"])
    return lead


def approve_reply(reply, user):
    """Approve a draft once, email it if email is connected, and mark the lead contacted."""
    with transaction.atomic():
        reply = Reply.objects.select_for_update().select_related("lead__company").get(pk=reply.pk)
        if reply.status == Reply.Status.APPROVED:
            return reply  # A double click must not email the customer twice.
        reply.status = Reply.Status.APPROVED
        reply.approved_by = user
        reply.approved_at = timezone.now()
        reply.save(update_fields=["status", "approved_by", "approved_at"])
        if reply.lead.status == Lead.Status.NEW:
            change_status(reply.lead, Lead.Status.CONTACTED, user)

    # Demo companies never send real email.
    lead = reply.lead
    if settings.EMAIL_IS_CONNECTED and lead.email and not lead.company.is_demo:
        try:
            send_mail(
                f"Your enquiry to {lead.company.name}",
                reply.body,
                settings.DEFAULT_FROM_EMAIL,
                [lead.email],
            )
            reply.emailed = True
            reply.save(update_fields=["emailed"])
        except Exception:
            logger.exception("Could not email reply %s", reply.pk)
    return reply