"""Custom DRF permission classes for News Feed roles."""

from django.contrib.auth import get_user_model
from rest_framework.permissions import (
    BasePermission,
    SAFE_METHODS,
)


def is_editor_user(user) -> bool:
    """Return True if user has Editor role or group."""
    if not user or not user.is_authenticated:
        return False
    user_model = get_user_model()
    has_role = (
        getattr(user, "role", None)
        == user_model.Role.EDITOR
    )
    in_group = user.groups.filter(name="Editor").exists()
    return has_role or in_group


def is_journalist_user(user) -> bool:
    """Return True if user has Journalist role or group."""
    if not user or not user.is_authenticated:
        return False
    user_model = get_user_model()
    has_role = (
        getattr(user, "role", None)
        == user_model.Role.JOURNALIST
    )
    in_group = user.groups.filter(
        name="Journalist"
    ).exists()
    return has_role or in_group


class ArticleRolePermission(BasePermission):
    """Enforce role access for article endpoints."""

    def has_permission(self, request, view) -> bool:
        """Check method-level permissions by user role."""
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        if request.method == "POST":
            return is_journalist_user(user)
        if request.method in ("PUT", "PATCH", "DELETE"):
            return is_editor_user(user) or is_journalist_user(
                user
            )
        return False

    def has_object_permission(
        self, request, view, obj
    ) -> bool:
        """Check object-level edit/delete permissions."""
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            if obj.approved or is_editor_user(user):
                return True
            return obj.author_id == user.pk
        if is_editor_user(user):
            return True
        if is_journalist_user(user):
            return obj.author_id == user.pk
        return False
