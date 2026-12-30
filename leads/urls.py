from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("leads", views.LeadViewSet, basename="lead")

urlpatterns = [
    path("", include(router.urls)),
    path("replies/<int:pk>/", views.ReplyView.as_view()),
    path("enquiry/<uuid:form_key>/", views.EnquiryView.as_view()),
    path("dashboard/", views.DashboardView.as_view()),
    path("reminders/", views.ReminderView.as_view()),
]