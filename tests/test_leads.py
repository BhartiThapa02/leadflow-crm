from datetime import timedelta

from django.core import mail
from django.utils import timezone
from rest_framework.test import APIClient

from leads.models import Lead, Reminder, Reply
from leads.services import approve_reply
from leads.tasks import send_reminders


def test_enquiry_becomes_a_lead_with_a_summary_and_a_draft(alpha, run_jobs):
    data = {
        "name": "Asha",
        "email": "asha@x.example",
        "message": "Need a Python course for 5 staff, budget 50,000, want to start next week.",
    }
    with run_jobs():
        response = APIClient().post(f"/api/enquiry/{alpha.company.form_key}/", data)
    assert response.status_code == 201
    lead = Lead.objects.get(name="Asha")
    assert (lead.insight.urgency, lead.insight.budget, lead.insight.people) == ("high", 50000, 5)
    assert lead.replies.get().status == "draft"


def test_spam_bots_are_ignored_quietly(alpha):
    data = {"name": "Bot", "email": "b@x.example", "message": "Buy now!", "website": "spam.example"}
    assert APIClient().post(f"/api/enquiry/{alpha.company.form_key}/", data).status_code == 201
    assert not Lead.objects.filter(name="Bot").exists()


def test_enquiry_needs_a_way_to_reply(alpha):
    data = {"name": "Asha", "message": "Hello there"}
    assert APIClient().post(f"/api/enquiry/{alpha.company.form_key}/", data).status_code == 400


def test_status_change_is_written_in_the_history(alpha):
    client = alpha.client(alpha.sales)
    url = f"/api/leads/{alpha.lead.pk}/"
    data = client.patch(url, {"status": "contacted"}).data
    assert data["status_changes"][0]["new_status"] == "contacted"
    assert data["first_contacted_at"]
    assert len(client.patch(url, {"status": "contacted"}).data["status_changes"]) == 1


def test_approving_twice_sends_one_email(alpha, settings):
    settings.EMAIL_IS_CONNECTED = True
    reply = Reply.objects.create(lead=alpha.lead, body="Hi! Shall we talk?", written_by="template")
    approve_reply(reply, alpha.sales)
    approve_reply(reply, alpha.sales)
    assert len(mail.outbox) == 1
    alpha.lead.refresh_from_db()
    reply.refresh_from_db()
    assert alpha.lead.status == "contacted"
    assert reply.emailed and reply.approved_by == alpha.sales


def test_approved_reply_cannot_be_changed(alpha):
    reply = Reply.objects.create(lead=alpha.lead, body="Hi", written_by="person", status="approved")
    assert alpha.client().patch(f"/api/replies/{reply.pk}/", {"body": "x"}).status_code == 400


def test_waiting_lead_is_reminded_once(alpha):
    assert send_reminders() == 0  # It only just arrived.
    Lead.objects.update(created_at=timezone.now() - timedelta(hours=5))
    assert send_reminders() == 1
    assert send_reminders() == 0
    assert Reminder.objects.get().user == alpha.manager  # No owner, so the manager hears about it.


def test_late_follow_up_reminds_the_owner_again_for_a_new_date(alpha):
    past = timezone.now() - timedelta(minutes=10)
    Lead.objects.update(owner=alpha.sales, follow_up_at=past, status="contacted")
    assert send_reminders() == 1
    assert Reminder.objects.get().user == alpha.sales
    assert send_reminders() == 0
    Lead.objects.update(reminded_at=past - timedelta(days=1))
    assert send_reminders() == 1


def test_won_leads_are_not_reminded(alpha):
    Lead.objects.update(status="won", follow_up_at=timezone.now() - timedelta(days=1))
    assert send_reminders() == 0


def test_late_follow_up_comes_before_one_that_is_not_due(alpha):
    Lead.objects.all().delete()
    now = timezone.now()
    for name, hours in [("Not due", 5), ("Late", -5)]:
        Lead.objects.create(
            company=alpha.company, name=name, status="contacted", message="Hi",
            follow_up_at=now + timedelta(hours=hours),
        )
    today = alpha.client().get("/api/dashboard/").data["today"]
    assert [lead["name"] for lead in today] == ["Late", "Not due"]


def test_filters(alpha):
    Lead.objects.create(company=alpha.company, name="Zoya", message="React please", status="won")
    client = alpha.client()
    assert client.get("/api/leads/?status=won").data["count"] == 1
    assert client.get("/api/leads/?search=react").data["results"][0]["name"] == "Zoya"
