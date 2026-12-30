import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from accounts.models import Company, User
from leads.models import Lead


@pytest.fixture(autouse=True)
def safe_settings(settings):
    """Tests never call the real Gemini, never send email, and run background jobs at once."""
    settings.GEMINI_API_KEY = ""
    settings.EMAIL_IS_CONNECTED = False
    settings.BACKGROUND_JOBS_INLINE = True
    settings.SECURE_SSL_REDIRECT = False
    cache.clear()  # Forget request limits from the test before.


class Team:
    """A company with a manager, a salesperson and one lead."""

    def __init__(self, name):
        self.company = Company.objects.create(name=name)
        slug = name.lower()
        self.manager = User.objects.create_user(
            f"manager@{slug}.example", "a-Good-pass-42", company=self.company, role="manager"
        )
        self.sales = User.objects.create_user(
            f"sales@{slug}.example", "a-Good-pass-42", company=self.company
        )
        self.lead = Lead.objects.create(
            company=self.company, name=f"{name} Customer", email="c@x.example", message="Hello there"
        )

    def client(self, user=None):
        client = APIClient()
        client.force_authenticate(user or self.manager)
        return client


@pytest.fixture
def alpha(db):
    return Team("Alpha")


@pytest.fixture
def beta(db):
    return Team("Beta")


@pytest.fixture
def run_jobs(django_capture_on_commit_callbacks):
    """Run the background jobs that start inside this block."""
    return lambda: django_capture_on_commit_callbacks(execute=True)
