import uuid

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class Company(models.Model):
    """One business that uses LeadFlow. All data belongs to exactly one company."""

    name = models.CharField(max_length=120)
    # Used in the public enquiry link. It is random, so nobody can guess another company's link.
    form_key = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    reply_within_hours = models.PositiveSmallIntegerField(
        default=4, help_text="Remind the team if a new lead waits longer than this."
    )
    is_demo = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "companies"

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    """Creates users who log in with an email instead of a username."""

    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("An email address is required.")
        user = self.model(email=email.strip().lower(), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        return self.create_user(email, password, **extra)

    def get_by_natural_key(self, email):
        return self.get(email__iexact=email)


class User(AbstractUser):
    class Role(models.TextChoices):
        MANAGER = "manager", "Manager"
        SALESPERSON = "salesperson", "Salesperson"

    username = None
    email = models.EmailField(unique=True)
    # Empty only for the site admin, who belongs to no company.
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="users", null=True, blank=True
    )
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.SALESPERSON)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    @property
    def is_manager(self):
        return self.role == self.Role.MANAGER

    @property
    def display_name(self):
        return self.get_full_name() or self.email

    def __str__(self):
        return self.display_name