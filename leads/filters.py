import django_filters
from django.db.models import Q
from django.utils import timezone

from .models import Lead


class LeadFilter(django_filters.FilterSet):
    search = django_filters.CharFilter(method="by_text")
    urgency = django_filters.CharFilter(field_name="insight__urgency")
    mine = django_filters.BooleanFilter(method="by_me")
    late = django_filters.BooleanFilter(method="by_late")

    class Meta:
        model = Lead
        fields = ["status", "source", "owner"]

    def by_text(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value) | Q(email__icontains=value) | Q(message__icontains=value)
        )

    def by_me(self, queryset, name, value):
        return queryset.filter(owner=self.request.user) if value else queryset

    def by_late(self, queryset, name, value):
        if not value:
            return queryset
        return queryset.filter(status__in=Lead.OPEN, follow_up_at__lte=timezone.now())