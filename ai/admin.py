from django.contrib import admin

from .models import CompanyFact, LeadInsight, QualityRun

admin.site.register(CompanyFact, list_display=["title", "company", "updated_at"])
admin.site.register(LeadInsight, list_display=["lead", "urgency", "need", "read_by"])
admin.site.register(QualityRun, list_display=["reader", "samples", "failed", "created_at"])
