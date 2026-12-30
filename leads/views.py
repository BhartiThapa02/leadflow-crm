from datetime import timedelta

from django.conf import settings
from django.db.models import Avg, Count, F, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.models import Company
from accounts.permissions import IsManager
from accounts.views import PublicView
from config.background import run_in_background

from . import services
from .filters import LeadFilter
from .models import Lead, Reminder, Reply
from .serializers import (
    EnquirySerializer,
    LeadDetailSerializer,
    LeadSerializer,
    NoteSerializer,
    ReminderSerializer,
    ReplySerializer,
)
from .tasks import read_new_lead


class LeadViewSet(viewsets.ModelViewSet):
    filterset_class = LeadFilter
    http_method_names = ["get", "post", "patch", "delete"]

    def get_queryset(self):
        # The most important line in the app: a user only ever sees their own company's leads.
        # Another company's lead gives "not found", exactly like a lead that doesn't exist.
        leads = Lead.objects.filter(company=self.request.user.company)
        leads = leads.select_related("owner", "insight")
        if self.action != "list":
            leads = leads.prefetch_related(
                "notes__author", "status_changes__changed_by", "replies__approved_by"
            )
        return leads

    def get_serializer_class(self):
        return LeadSerializer if self.action == "list" else LeadDetailSerializer

    def get_permissions(self):
        return [IsManager()] if self.action == "destroy" else super().get_permissions()

    def get_throttles(self):
        if self.action == "draft":
            self.throttle_scope = "ai"
            return [ScopedRateThrottle()]
        return super().get_throttles()

    def perform_create(self, serializer):
        user = self.request.user
        lead = serializer.save(
            company=user.company, owner=serializer.validated_data.get("owner", user)
        )
        run_in_background(read_new_lead, lead.pk)

    def perform_update(self, serializer):
        new_status = serializer.validated_data.pop("status", None)
        lead = serializer.save()
        if new_status:
            services.change_status(lead, new_status, self.request.user)

    def update(self, request, *args, **kwargs):
        super().update(request, *args, **kwargs)
        return Response(self.get_serializer(self.get_object()).data)

    @action(detail=True, methods=["post"])
    def notes(self, request, pk=None):
        serializer = NoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(lead=self.get_object(), author=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def draft(self, request, pk=None):
        """Write a fresh draft, for example after new company facts were added."""
        from ai.writer import draft_reply

        return Response(ReplySerializer(draft_reply(self.get_object())).data)


class ReplyView(APIView):
    """Edit a draft (PATCH) or approve it (POST)."""

    def get_reply(self, pk):
        return get_object_or_404(Reply, pk=pk, lead__company=self.request.user.company)

    def patch(self, request, pk):
        reply = self.get_reply(pk)
        if reply.status == Reply.Status.APPROVED:
            raise ValidationError("This reply is already approved, so it can't be changed.")
        serializer = ReplySerializer(reply, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def post(self, request, pk):
        return Response(ReplySerializer(services.approve_reply(self.get_reply(pk), request.user)).data)


class EnquiryView(PublicView):
    """The public form on a company's website. No login, so it is limited and gives little away."""

    throttle_scope = "enquiry"

    def get_throttles(self):
        return super().get_throttles() if self.request.method == "POST" else []

    def get(self, request, form_key):
        return Response({"company": get_object_or_404(Company, form_key=form_key).name})

    def post(self, request, form_key):
        company = get_object_or_404(Company, form_key=form_key)
        serializer = EnquirySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # A bot gets the same answer as a person, so it doesn't learn that it was caught.
        if not serializer.validated_data.pop("website", ""):
            lead = serializer.save(company=company, source=Lead.Source.WEBSITE)
            run_in_background(read_new_lead, lead.pk)
        return Response({"message": "Thank you. We received your enquiry."}, status=201)


class DashboardView(APIView):
    def get(self, request):
        leads = Lead.objects.filter(company=request.user.company)
        now = timezone.now()
        month_ago = now - timedelta(days=30)
        numbers = leads.aggregate(
            new=Count("pk", filter=Q(status="new")),
            contacted=Count("pk", filter=Q(status="contacted")),
            won=Count("pk", filter=Q(status="won")),
            lost=Count("pk", filter=Q(status="lost")),
            late=Count("pk", filter=Q(status__in=Lead.OPEN, follow_up_at__lte=now)),
            reply_time=Avg(
                F("first_contacted_at") - F("created_at"),
                filter=Q(first_contacted_at__isnull=False, created_at__gte=month_ago),
            ),
        )
        reply_time = numbers.pop("reply_time")
        # Whom to contact today: urgent first, then late follow-ups and new leads, longest wait first.
        waiting = leads.select_related("owner", "insight").filter(
            Q(status="new") | Q(status="contacted", follow_up_at__lte=now + timedelta(days=1))
        )
        rank = {"high": 0, "medium": 1, "low": 2}
        waiting = sorted(
            waiting,
            key=lambda lead: (
                rank[lead.insight.urgency] if hasattr(lead, "insight") else 1,
                bool(lead.status == "contacted" and lead.follow_up_at > now),
                lead.created_at,
            ),
        )
        return Response(
            {
                "counts": numbers,
                "average_reply_hours": reply_time and round(reply_time.total_seconds() / 3600, 1),
                "today": LeadSerializer(waiting[:12], many=True).data,
                "today_total": len(waiting),
                "email_connected": settings.EMAIL_IS_CONNECTED,
                "ai_connected": bool(settings.GEMINI_API_KEY),
            }
        )


class ReminderView(APIView):
    def get(self, request):
        reminders = Reminder.objects.filter(user=request.user, read_at__isnull=True)[:30]
        return Response(ReminderSerializer(reminders, many=True).data)

    def post(self, request):
        """Mark one reminder as read, or all of them when no id is sent."""
        reminders = Reminder.objects.filter(user=request.user, read_at__isnull=True)
        if request.data.get("id"):
            reminders = reminders.filter(pk=request.data["id"])
        reminders.update(read_at=timezone.now())
        return Response(status=status.HTTP_204_NO_CONTENT)