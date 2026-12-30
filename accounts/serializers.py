from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from .models import Company, User


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ["id", "name", "form_key", "reply_within_hours", "is_demo"]
        read_only_fields = ["form_key", "is_demo"]
        extra_kwargs = {"reply_within_hours": {"min_value": 1, "max_value": 720}}


class UserSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="display_name", read_only=True)

    class Meta:
        model = User
        fields = ["id", "name", "email", "role"]


class NewUserSerializer(serializers.Serializer):
    """Shared checks for signing up and for adding a teammate."""

    name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, validators=[validate_password])

    def validate_email(self, value):
        value = value.lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("This email already has an account.")
        return value


class RegisterSerializer(NewUserSerializer):
    company = serializers.CharField(max_length=120)

    @transaction.atomic
    def create(self, data):
        company = Company.objects.create(name=data["company"])
        return User.objects.create_user(
            data["email"],
            data["password"],
            first_name=data["name"],
            company=company,
            role=User.Role.MANAGER,
        )


class TeammateSerializer(NewUserSerializer):
    role = serializers.ChoiceField(choices=User.Role.choices)

    def create(self, data):
        return User.objects.create_user(
            data["email"],
            data["password"],
            first_name=data["name"],
            role=data["role"],
            company=self.context["request"].user.company,
        )
