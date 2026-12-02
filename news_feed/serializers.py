"""DRF serializers for the News Feed application.

Serializes users, publishers, articles, and newsletters, enforcing
editor-only approval changes on articles.
"""

from django.contrib.auth import get_user_model
from rest_framework import serializers
from news_feed.models import (
    Article,
    Newsletter,
    Publisher,
)


class UserSerializer(serializers.ModelSerializer):
    """Serializer for user accounts and subscription fields."""

    class Meta:
        """Metadata options for ``UserSerializer``."""

        model = get_user_model()
        fields = [
            "id",
            "username",
            "email",
            "role",
            "publisher_subs",
            "journalist_subs",
        ]
        read_only_fields = ["id"]


class PublisherSerializer(serializers.ModelSerializer):
    """Serializer for news publisher organizations."""

    class Meta:
        """Metadata options for ``PublisherSerializer``."""

        model = Publisher
        fields = [
            "id",
            "name",
            "editors",
            "journalists",
        ]
        read_only_fields = ["id"]


class ArticleSerializer(serializers.ModelSerializer):
    """Serializer for news articles with editor approval checks."""

    author_username = serializers.CharField(
        source="author.username",
        read_only=True,
    )
    publisher_name = serializers.CharField(
        source="publisher.name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        """Metadata options for ``ArticleSerializer``."""

        model = Article
        fields = [
            "id",
            "title",
            "content",
            "author",
            "author_username",
            "publisher",
            "publisher_name",
            "created_at",
            "approved",
        ]
        read_only_fields = ["id", "author", "created_at"]

    def _user_is_editor(self, user) -> bool:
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
        in_group = user.groups.filter(
            name="Editor"
        ).exists()
        return has_role or in_group

    def validate(self, attrs: dict) -> dict:
        """Ensure only editors can set or change article approval.

        :param attrs: Validated attribute dictionary from input data.
        :type attrs: dict
        :return: Validated attribute dictionary.
        :rtype: dict
        :raises rest_framework.serializers.ValidationError: If a
            non-editor attempts to approve or toggle approval.
        """
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if "approved" in attrs and not self._user_is_editor(
            user
        ):
            msg = "Only editors can approve articles."
            if self.instance is None and attrs["approved"]:
                raise serializers.ValidationError(
                    {"approved": msg}
                )
            if (
                self.instance is not None
                and attrs["approved"] != self.instance.approved
            ):
                raise serializers.ValidationError(
                    {"approved": msg}
                )
        return attrs


class NewsletterSerializer(serializers.ModelSerializer):
    """Serializer for curated newsletters."""

    class Meta:
        """Metadata options for ``NewsletterSerializer``."""

        model = Newsletter
        fields = [
            "id",
            "title",
            "description",
            "created_at",
            "author",
            "articles",
        ]
        read_only_fields = ["id", "author", "created_at"]
