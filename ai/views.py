import logging

from django.conf import settings
from rest_framework import serializers, viewsets
from rest_framework.permissions import SAFE_METHODS
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.permissions import IsManager
from config.background import run_in_background

from . import gemini
from .assistant import ask
from .knowledge import embed_fact
from .models import CompanyFact, QualityRun

logger = logging.getLogger(__name__)


class FactSerializer(serializers.ModelSerializer):
    class Meta:
        model = CompanyFact
        fields = ["id", "title", "content", "updated_at"]


class FactViewSet(viewsets.ModelViewSet):
    """Everyone can read the facts. Only managers change what the AI may tell customers."""

    serializer_class = FactSerializer
    pagination_class = None

    def get_queryset(self):
        return CompanyFact.objects.filter(company=self.request.user.company)

    def get_permissions(self):
        return super().get_permissions() if self.request.method in SAFE_METHODS else [IsManager()]

    def perform_create(self, serializer):
        fact = serializer.save(company=self.request.user.company)
        run_in_background(embed_fact, fact.pk)

    def perform_update(self, serializer):
        # The old numbers describe the old text, so remove them until new ones are ready.
        fact = serializer.save(embedding=None)
        run_in_background(embed_fact, fact.pk)


class QuestionSerializer(serializers.Serializer):
    question = serializers.CharField(max_length=500)


class AssistantView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai"

    def post(self, request):
        serializer = QuestionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not gemini.is_on():
            return Response(
                {"detail": "The assistant needs a Gemini key. Everything else works without it."},
                status=503,
            )
        try:
            return Response(ask(request.user.company, serializer.validated_data["question"]))
        except gemini.AIUnavailable as error:
            logger.warning("The assistant could not answer: %s", error)
            return Response(
                {"detail": "The AI didn't answer this time. Wait a minute and try again."},
                status=503,
            )


class QualityRunSerializer(serializers.ModelSerializer):
    cost_per_1000 = serializers.FloatField()

    class Meta:
        model = QualityRun
        fields = [
            "id", "reader", "samples", "failed", "accuracy", "mistakes",
            "average_ms", "cost_per_1000", "created_at",
        ]


class QualityView(APIView):
    """The latest result for each reader. The samples are made up, so all companies may see it."""

    def get(self, request):
        runs = QualityRun.objects.order_by("reader", "-created_at").distinct("reader")
        return Response(
            {
                "model": settings.GEMINI_MODEL,
                "runs": QualityRunSerializer(
                    sorted(runs, key=lambda run: run.reader == "rules"), many=True
                ).data,
            }
        )
