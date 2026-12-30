import hashlib

from django.conf import settings
from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle, SimpleRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .demo import create_demo_company
from .models import User
from .permissions import IsManager
from .serializers import (
    CompanySerializer,
    RegisterSerializer,
    TeammateSerializer,
    UserSerializer,
)

COOKIE_PATH = "/api/auth/"


def logged_in_response(user, code=status.HTTP_200_OK):
    """Give the browser two tokens.

    The short access token goes to React, which keeps it in memory. The long
    refresh token goes in a cookie that JavaScript cannot read, so a bad script
    on the page cannot steal it.
    """
    refresh = RefreshToken.for_user(user)
    response = Response({"access": str(refresh.access_token), **me(user)}, status=code)
    response.set_cookie(
        settings.REFRESH_COOKIE,
        str(refresh),
        max_age=int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()),
        path=COOKIE_PATH,
        httponly=True,
        secure=not settings.DEBUG,
        samesite="Strict",
    )
    return response


def me(user):
    return {"user": UserSerializer(user).data, "company": CompanySerializer(user.company).data}


class PublicView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]

    def get_authenticate_header(self, request):
        return "Bearer"  # Makes a failed login answer 401 ("who are you?") and not 403.


class RegisterView(PublicView):
    throttle_scope = "signup"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return logged_in_response(serializer.save(), status.HTTP_201_CREATED)


class DemoView(PublicView):
    """Create a private practice company so a visitor can try LeadFlow in one click."""

    throttle_scope = "signup"

    def post(self, request):
        return logged_in_response(create_demo_company(), status.HTTP_201_CREATED)


class LoginEmailThrottle(SimpleRateThrottle):
    """Limits tries for one email, even when they come from many computers."""

    scope = "login_email"

    def get_cache_key(self, request, view):
        email = str(request.data.get("email", "")).strip().lower()
        return self.cache_format % {"scope": self.scope, "ident": hash_email(email)}


def hash_email(email):
    return hashlib.sha256(email.encode()).hexdigest()


class LoginView(PublicView):
    throttle_scope = "login"
    throttle_classes = [ScopedRateThrottle, LoginEmailThrottle]

    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        password = str(request.data.get("password", ""))
        user = authenticate(request, username=email, password=password)
        # The message is the same for both mistakes, so nobody can test which emails exist.
        if user is None or user.company_id is None:
            raise AuthenticationFailed("The email or password is wrong.")
        return logged_in_response(user)


class RefreshView(PublicView):
    throttle_classes = []

    def post(self, request):
        try:
            token = RefreshToken(request.COOKIES.get(settings.REFRESH_COOKIE, ""))
            user = User.objects.select_related("company").get(
                pk=token["user_id"], is_active=True, company__isnull=False
            )
        except (TokenError, User.DoesNotExist, KeyError):
            raise AuthenticationFailed("Please log in again.")
        return Response({"access": str(token.access_token), **me(user)})


class LogoutView(PublicView):
    throttle_classes = []

    def post(self, request):
        try:
            RefreshToken(request.COOKIES.get(settings.REFRESH_COOKIE, "")).blacklist()
        except TokenError:
            pass  # Already expired: the user is logged out anyway.
        response = Response(status=status.HTTP_204_NO_CONTENT)
        response.delete_cookie(settings.REFRESH_COOKIE, path=COOKIE_PATH, samesite="Strict")
        return response


class CompanyView(APIView):
    permission_classes = [IsManager]

    def patch(self, request):
        serializer = CompanySerializer(request.user.company, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class TeamView(APIView):
    def get_permissions(self):
        return [IsManager()] if self.request.method == "POST" else super().get_permissions()

    def get(self, request):
        users = request.user.company.users.filter(is_active=True).order_by("first_name")
        return Response(UserSerializer(users, many=True).data)

    def post(self, request):
        serializer = TeammateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        return Response(UserSerializer(serializer.save()).data, status=status.HTTP_201_CREATED)
