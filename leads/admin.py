from django.contrib import admin

from .models import Lead, Note, Reminder, Reply, StatusChange


class NoteInline(admin.TabularInline):
    model = Note
    extra = 0


class StatusChangeInline(admin.TabularInline):
    """History is shown but can't be edited, so it stays trustworthy."""

    model = StatusChange
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ["name", "company", "status", "owner", "follow_up_at", "created_at"]
    list_filter = ["status", "source", "company"]
    search_fields = ["name", "email", "message"]
    list_select_related = ["company", "owner"]
    inlines = [NoteInline, StatusChangeInline]


@admin.register(Reply)
class ReplyAdmin(admin.ModelAdmin):
    list_display = ["lead", "status", "written_by", "approved_by", "emailed", "created_at"]
    list_filter = ["status", "written_by"]


admin.site.register(Reminder)
