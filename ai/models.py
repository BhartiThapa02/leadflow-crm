from django.db import models
from pgvector.django import HnswIndex, VectorField

EMBEDDING_SIZE = 768


class LeadInsight(models.Model):
    """What the AI understood from an enquiry. One per lead."""

    class Urgency(models.TextChoices):
        HIGH = "high", "High"
        MEDIUM = "medium", "Medium"
        LOW = "low", "Low"

    lead = models.OneToOneField("leads.Lead", on_delete=models.CASCADE, related_name="insight")
    summary = models.CharField(max_length=300)
    need = models.CharField(max_length=200, blank=True)
    budget = models.PositiveBigIntegerField(null=True, blank=True)
    people = models.PositiveIntegerField(null=True, blank=True)
    start_when = models.CharField(max_length=100, blank=True)
    urgency = models.CharField(max_length=10, choices=Urgency.choices)
    # Shows staff whether Gemini or the simple keyword rules read the message.
    read_by = models.CharField(max_length=60)
    created_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.summary


class CompanyFact(models.Model):
    """One thing the AI may tell customers, such as a price or a course detail."""

    company = models.ForeignKey("accounts.Company", on_delete=models.CASCADE, related_name="facts")
    title = models.CharField(max_length=120)
    content = models.TextField(max_length=2000)
    # Empty when Gemini is off. Search then falls back to matching words.
    embedding = VectorField(dimensions=EMBEDDING_SIZE, null=True, blank=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title"]
        indexes = [
            HnswIndex(name="fact_embedding", fields=["embedding"], opclasses=["vector_cosine_ops"])
        ]

    def __str__(self):
        return self.title


class QualityRun(models.Model):
    """One run of the 30 sample enquiries, so results can be compared over time."""

    reader = models.CharField(max_length=60)
    samples = models.PositiveSmallIntegerField()
    failed = models.PositiveSmallIntegerField(default=0)
    accuracy = models.JSONField(help_text="Percent correct for each field, and overall")
    mistakes = models.JSONField(default=list)
    average_ms = models.PositiveIntegerField()
    cost_per_1000 = models.DecimalField(max_digits=8, decimal_places=4, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
