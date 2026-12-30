from rest_framework.permissions import BasePermission


class InCompany(BasePermission):
    """The user is logged in and belongs to a company."""

    message = "Please log in with a company account."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.company_id)


class IsManager(InCompany):
    message = "Only a manager can do this."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.is_manager
