from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("facts", views.FactViewSet, basename="fact")

urlpatterns = [
    path("", include(router.urls)),
    path("assistant/", views.AssistantView.as_view()),
    path("quality/", views.QualityView.as_view()),
]
