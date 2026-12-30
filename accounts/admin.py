from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Company, User


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ["name", "reply_within_hours", "is_demo", "created_at"]
    search_fields = ["name"]
    readonly_fields = ["form_key"]


@admin.register(User)
class LeadFlowUserAdmin(UserAdmin):
    ordering = ["email"]
    list_display = ["email", "first_name", "company", "role", "is_staff"]
    list_filter = ["role", "is_staff"]
    search_fields = ["email", "first_name"]
    fieldsets = [
        (None, {"fields": ["email", "password"]}),
        ("Person", {"fields": ["first_name", "last_name", "company", "role"]}),
        ("Access", {"fields": ["is_active", "is_staff", "is_superuser"]}),
    ]
    add_fieldsets = [
        (None, {"fields": ["email", "company", "role", "password1", "password2"]}),
    ]