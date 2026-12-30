from django.conf import settings
from django.contrib import admin
from django.http import FileResponse, HttpResponse, JsonResponse
from django.urls import include, path, re_path


def health(request):
    return JsonResponse({"status": "ok"})


def react_app(request):
    """Send the React page for every address that is not an API or admin page."""
    page = settings.FRONTEND_DIST / "index.html"
    if not page.exists():
        return HttpResponse(
            "The API is running. Start the React screens with: cd frontend, npm run dev",
            content_type="text/plain",
        )
    return FileResponse(page.open("rb"), content_type="text/html")


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health),
    path("api/auth/", include("accounts.urls")),
    path("api/", include("leads.urls")),
    path("api/", include("ai.urls")),
    re_path(r"^(?!api/|admin/|static/|assets/).*$", react_app),
]
