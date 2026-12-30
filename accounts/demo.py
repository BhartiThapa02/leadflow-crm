"""Builds a private practice company with made-up customers."""

import secrets
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from ai.models import CompanyFact, LeadInsight
from leads.models import Lead, Note, Reminder, Reply, StatusChange

from .models import Company, User

FACTS = [
    ("Python course", "8 weeks, live online classes. Rs 12,000 per person. The next batch starts on the first Monday of each month."),
    ("Team training", "Groups of 5 or more get 15% off. We can teach online or at your office."),
    ("Full stack course", "6 months, covers Django and React. Rs 45,000, or 6 monthly payments of Rs 7,500."),
    ("Weekend classes", "Saturday and Sunday, 10 am to 1 pm. Every course has a weekend option."),
    ("Placement help", "We help with your resume and give 3 mock interviews. We do not promise a job."),
]

# name, hours ago, status, follow-up in hours, message, (summary, need, budget, people, start, urgency)
LEADS = [
    ("Asha Verma", 6, "new", None, "Need a Python course for 5 staff, budget 50,000, want to start next week.",
     ("Wants Python training for 5 staff, starting next week.", "Python course", 50000, 5, "next week", "high")),
    ("Imran Sheikh", 27, "new", None, "Our trainer left. We need someone for React for 20 students this week, please call.",
     ("Needs a React trainer for 20 students this week after losing their trainer.", "React training", None, 20, "this week", "high")),
    ("Neha Joshi", 3, "new", None, "What is the fee for the full stack course? Can I pay monthly?",
     ("Asks for the full stack course fee and monthly payments.", "Full stack course", None, None, "", "medium")),
    ("Daniel Pinto", 49, "contacted", -5, "We want weekend classes for 3 people in our office. Budget 40k.",
     ("Wants weekend classes for 3 people.", "Weekend classes", 40000, 3, "", "medium")),
    ("Kavita Rao", 72, "contacted", 20, "Do you help with placement after the course?",
     ("Asks whether placement help is included.", "Placement help", None, None, "", "medium")),
    ("Rohit Negi", 30, "new", 30, "Just exploring options, no hurry. Maybe next year.",
     ("Exploring courses for next year.", "Course options", None, None, "next year", "low")),
    ("Sunita Bisht", 160, "won", None, "Python course for my son, please share details.",
     ("Wants the Python course for her son.", "Python course", None, 1, "", "medium")),
    ("Farah Khan", 200, "won", None, "Team training for 8 people, budget 90,000.",
     ("Wants team training for 8 people.", "Team training", 90000, 8, "", "medium")),
    ("Vikram Singh", 240, "lost", None, "Looking for a free course.",
     ("Wants a free course.", "Free course", None, None, "", "low")),
]


@transaction.atomic
def create_demo_company():
    now = timezone.now()
    # Old practice companies are removed whenever a new one is made.
    Company.objects.filter(is_demo=True, created_at__lt=now - timedelta(days=1)).delete()

    company = Company.objects.create(name="Pine Hill Academy", is_demo=True)
    code = secrets.token_hex(6)
    # No password is set, so nobody can log in to these accounts from the login page.
    manager = User.objects.create_user(
        f"manager-{code}@demo.example", first_name="Meera (you)", company=company, role="manager"
    )
    sales = User.objects.create_user(
        f"sales-{code}@demo.example", first_name="Arjun", company=company, role="salesperson"
    )
    CompanyFact.objects.bulk_create(
        CompanyFact(company=company, title=title, content=content) for title, content in FACTS
    )

    for number, (name, ago, status, follow_up, message, read) in enumerate(LEADS):
        created = now - timedelta(hours=ago)
        lead = Lead.objects.create(
            company=company,
            name=name,
            email=f"{name.split()[0].lower()}@customer.example",
            message=message,
            status=status,
            owner=[manager, sales, None][number % 3],
            follow_up_at=now + timedelta(hours=follow_up) if follow_up else None,
        )
        contacted = created + timedelta(hours=2) if status != "new" else None
        Lead.objects.filter(pk=lead.pk).update(created_at=created, first_contacted_at=contacted)
        fields = ["summary", "need", "budget", "people", "start_when", "urgency"]
        LeadInsight.objects.create(lead=lead, read_by="sample", **dict(zip(fields, read)))
        if status != "new":
            change = StatusChange.objects.create(
                lead=lead, old_status="new", new_status="contacted", changed_by=sales
            )
            StatusChange.objects.filter(pk=change.pk).update(created_at=contacted)
        if status in ("won", "lost"):
            change = StatusChange.objects.create(
                lead=lead, old_status="contacted", new_status=status, changed_by=sales
            )
            StatusChange.objects.filter(pk=change.pk).update(created_at=created + timedelta(days=2))
        if name == "Asha Verma":
            Reply.objects.create(
                lead=lead,
                written_by="sample",
                sources=["Python course", "Team training"],
                body=(
                    "Hi Asha,\n\nThank you for writing to Pine Hill Academy. Our Python course is 8 weeks "
                    "of live online classes at Rs 12,000 per person. Groups of 5 or more get 15% off, so "
                    "your team of 5 would come to Rs 51,000.\n\nThe next batch starts on the first Monday "
                    "of the month. A colleague will confirm whether we can start sooner for you.\n\n"
                    "Are you free for a 10-minute call tomorrow?\n\nPine Hill Academy team"
                ),
            )
        if name == "Daniel Pinto":
            Note.objects.create(lead=lead, author=sales, text="Called. He will check dates with his team.")
            Reminder.objects.create(
                user=manager, lead=lead, text="Follow up with Daniel Pinto: the date you set has passed."
            )
            Lead.objects.filter(pk=lead.pk).update(reminded_at=now)
    return manager
