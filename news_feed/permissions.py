"""Custom DRF permission helpers and classes for News Feed roles.

Provides role-check helpers for editors and journalists as well as
object- and view-level permission enforcement for articles.
"""

from django.contrib.auth import get_user_model
from rest_framework.permissions import (
    BasePermission,
    SAFE_METHODS,
)


def is_editor_user(user) -> bool:
    """Return ``True`` if ``user`` has the Editor role or group.

    :param user: User instance to evaluate.
    :type user: django.contrib.auth.models.AbstractUser | None
    :return: Whether the user is an authenticated editor.
    :rtype: bool
    """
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
    """Return ``True`` if ``user`` has the Journalist role or group.

    :param user: User instance to evaluate.
    :type user: django.contrib.auth.models.AbstractUser | None
    :return: Whether the user is an authenticated journalist.
    :rtype: bool
    """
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
    """Enforce role-based view and object permissions for articles."""

    def has_permission(self, request, view) -> bool:
        """Check method-level permissions for the requesting user.

        :param request: Incoming DRF request.
        :type request: rest_framework.request.Request
        :param view: View handling the request.
        :type view: rest_framework.views.APIView
        :return: Whether the HTTP method is permitted for the user.
        :rtype: bool
        """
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
        """Check object-level read, update, and delete permissions.

        :param request: Incoming DRF request.
        :type request: rest_framework.request.Request
        :param view: View handling the request.
        :type view: rest_framework.views.APIView
        :param obj: Target ``Article`` instance.
        :type obj: news_feed.models.Article
        :return: Whether the action is permitted on ``obj``.
        :rtype: bool
        """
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
