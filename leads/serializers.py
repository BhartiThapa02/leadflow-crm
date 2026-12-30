from rest_framework import serializers

from accounts.models import User
from ai.models import LeadInsight

from .models import Lead, Note, Reminder, Reply, StatusChange


class InsightSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeadInsight
        fields = ["summary", "need", "budget", "people", "start_when", "urgency", "read_by"]


class NoteSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="author.display_name", read_only=True, default="Former teammate")

    class Meta:
        model = Note
        fields = ["id", "text", "author", "created_at"]


class StatusChangeSerializer(serializers.ModelSerializer):
    changed_by = serializers.CharField(source="changed_by.display_name", default="LeadFlow")

    class Meta:
        model = StatusChange
        fields = ["id", "old_status", "new_status", "changed_by", "created_at"]


class ReplySerializer(serializers.ModelSerializer):
    approved_by = serializers.CharField(
        source="approved_by.display_name", read_only=True, default=None
    )

    class Meta:
        model = Reply
        fields = [
            "id", "body", "sources", "written_by", "status",
            "approved_by", "approved_at", "emailed", "created_at",
        ]
        read_only_fields = ["sources", "written_by", "status", "approved_at", "emailed"]


class CompanyUserField(serializers.PrimaryKeyRelatedField):
    """Accepts only people from the logged-in user's own company."""

    def get_queryset(self):
        return User.objects.filter(
            company_id=self.context["request"].user.company_id, is_active=True
        )


class LeadSerializer(serializers.ModelSerializer):
    owner = CompanyUserField(allow_null=True, required=False)
    owner_name = serializers.CharField(source="owner.display_name", read_only=True, default=None)
    insight = InsightSerializer(read_only=True, default=None)

    class Meta:
        model = Lead
        fields = [
            "id", "name", "email", "phone", "message", "source", "status", "owner",
            "owner_name", "follow_up_at", "first_contacted_at", "created_at", "insight",
        ]
        read_only_fields = ["first_contacted_at"]

    def validate(self, data):
        email = data.get("email", getattr(self.instance, "email", ""))
        phone = data.get("phone", getattr(self.instance, "phone", ""))
        if not email and not phone:
            raise serializers.ValidationError("Add an email or a phone number, so you can reply.")
        return data


class LeadDetailSerializer(LeadSerializer):
    notes = NoteSerializer(many=True, read_only=True)
    status_changes = StatusChangeSerializer(many=True, read_only=True)
    replies = ReplySerializer(many=True, read_only=True)

    class Meta(LeadSerializer.Meta):
        fields = LeadSerializer.Meta.fields + ["notes", "status_changes", "replies"]


class EnquirySerializer(serializers.ModelSerializer):
    """The public form. It lists the few fields a stranger may set, and nothing else."""

    # Hidden on the page. People leave it empty; spam bots fill it in.
    website = serializers.CharField(required=False, allow_blank=True, write_only=True)

    class Meta:
        model = Lead
        fields = ["name", "email", "phone", "message", "website"]
        extra_kwargs = {"message": {"min_length": 5}}

    validate = LeadSerializer.validate


class ReminderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reminder
        fields = ["id", "lead", "text", "created_at"]