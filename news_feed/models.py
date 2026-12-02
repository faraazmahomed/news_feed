"""Database models and role group setup for the News Feed app.

Defines custom users, publishers, articles, newsletters, and a helper
to provision role-based permission groups.
"""

from django.contrib.auth.models import (
    AbstractUser,
    Group,
    Permission,
)
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import models


class User(AbstractUser):
    """Custom user model supporting roles and subscriptions.

    Users can act as readers with publisher/journalist
    subscriptions, editors, or journalists authoring articles and
    newsletters.
    """

    class Role(models.TextChoices):
        """Available role choices for application users."""

        READER = "reader", "Reader"
        EDITOR = "editor", "Editor"
        JOURNALIST = "journalist", "Journalist"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.READER,
    )
    publisher_subs = models.ManyToManyField(
        "Publisher",
        blank=True,
        related_name="reader_subscribers",
    )
    journalist_subs = models.ManyToManyField(
        "self",
        symmetrical=False,
        blank=True,
        related_name="reader_followers",
    )

    def get_publisher_subscriptions(self):
        """Return publisher subscriptions for reader users.

        :return: Queryset of subscribed publishers, or ``None`` if the
            user is not a reader.
        :rtype: django.db.models.QuerySet | None
        """
        if self.role != self.Role.READER:
            return None
        return self.publisher_subs.all()

    def get_journalist_subscriptions(self):
        """Return journalist subscriptions for reader users.

        :return: Queryset of followed journalists, or ``None`` if the
            user is not a reader.
        :rtype: django.db.models.QuerySet | None
        """
        if self.role != self.Role.READER:
            return None
        return self.journalist_subs.all()

    def get_independent_articles(self):
        """Return articles without a publisher for journalists.

        :return: Queryset of independent articles, or ``None`` if the
            user is not a journalist.
        :rtype: django.db.models.QuerySet | None
        """
        if self.role != self.Role.JOURNALIST:
            return None
        return self.articles.filter(publisher__isnull=True)

    def get_independent_newsletters(self):
        """Return newsletters with publisher-free articles.

        :return: Queryset of matching newsletters for journalists, or
            ``None`` if the user is not a journalist.
        :rtype: django.db.models.QuerySet | None
        """
        if self.role != self.Role.JOURNALIST:
            return None
        return self.newsletters.filter(
            articles__publisher__isnull=True
        ).distinct()

    def apply_role_rules(self) -> None:
        """Clear subscriptions when the user is not a reader."""
        if not self.pk:
            return
        if self.role != self.Role.READER:
            self.publisher_subs.clear()
            self.journalist_subs.clear()

    def sync_role_group(self) -> None:
        """Assign the user to the group matching their current role."""
        if not self.pk:
            return
        group_name = self.role.capitalize()
        group, _ = Group.objects.get_or_create(
            name=group_name
        )
        role_groups = Group.objects.filter(
            name__in=["Reader", "Editor", "Journalist"]
        )
        self.groups.remove(*role_groups)
        self.groups.add(group)

    def save(self, *args, **kwargs) -> None:
        """Persist the user and enforce role rules and group sync.

        :param args: Positional arguments passed to ``AbstractUser.save``.
        :param kwargs: Keyword arguments passed to ``AbstractUser.save``.
        """
        super().save(*args, **kwargs)
        self.apply_role_rules()
        self.sync_role_group()


class Publisher(models.Model):
    """Represents a news publisher organization."""

    name = models.CharField(max_length=120, unique=True)
    editors = models.ManyToManyField(
        User,
        blank=True,
        related_name="edited_publishers",
    )
    journalists = models.ManyToManyField(
        User,
        blank=True,
        related_name="journalist_publishers",
    )

    class Meta:
        """Metadata options for ``Publisher``."""

        ordering = ["name"]

    def __str__(self) -> str:
        """Return the publisher name.

        :return: Publisher name string.
        :rtype: str
        """
        return self.name


class Article(models.Model):
    """Represents a news article authored for a publisher or independently."""

    title = models.CharField(max_length=200)
    content = models.TextField()
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="articles",
    )
    publisher = models.ForeignKey(
        Publisher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="articles",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    approved = models.BooleanField(default=False)

    class Meta:
        """Metadata options for ``Article``."""

        ordering = ["-created_at"]
        permissions = [
            ("can_approve_article", "Can approve articles"),
        ]

    def clean(self) -> None:
        """Validate that the article has a journalist author or publisher.

        :raises django.core.exceptions.ValidationError: If neither a
            journalist author nor a publisher is assigned.
        """
        is_journalist = (
            self.author_id is not None
            and self.author.role == User.Role.JOURNALIST
        )
        has_publisher = self.publisher_id is not None
        if not is_journalist and not has_publisher:
            raise ValidationError(
                "Article needs a journalist or publisher."
            )

    def save(self, *args, **kwargs) -> None:
        """Run full model validation before saving the article.

        :param args: Positional arguments passed to ``models.Model.save``.
        :param kwargs: Keyword arguments passed to ``models.Model.save``.
        """
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        """Return the article title.

        :return: Article title string.
        :rtype: str
        """
        return self.title


class Newsletter(models.Model):
    """Curated collection of articles compiled by an author."""

    title = models.CharField(max_length=200)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="newsletters",
    )
    articles = models.ManyToManyField(
        Article,
        blank=True,
        related_name="newsletters",
    )

    class Meta:
        """Metadata options for ``Newsletter``."""

        ordering = ["-created_at"]

    def __str__(self) -> str:
        """Return the newsletter title.

        :return: Newsletter title string.
        :rtype: str
        """
        return self.title


def ensure_role_permissions() -> None:
    """Create role groups and assign model-level permissions.

    Provisions ``Reader``, ``Editor``, and ``Journalist`` groups with
    their corresponding ``Article`` and ``Newsletter`` permissions.
    """
    article_ct = ContentType.objects.get_for_model(Article)
    newsletter_ct = ContentType.objects.get_for_model(
        Newsletter
    )

    art_perms = Permission.objects.filter(
        content_type=article_ct
    )
    news_perms = Permission.objects.filter(
        content_type=newsletter_ct
    )

    reader_group, _ = Group.objects.get_or_create(
        name="Reader"
    )
    reader_group.permissions.set([
        art_perms.get(codename="view_article"),
        news_perms.get(codename="view_newsletter"),
    ])

    editor_group, _ = Group.objects.get_or_create(
        name="Editor"
    )
    editor_group.permissions.set([
        art_perms.get(codename="view_article"),
        art_perms.get(codename="change_article"),
        art_perms.get(codename="delete_article"),
        art_perms.get(codename="can_approve_article"),
        news_perms.get(codename="view_newsletter"),
        news_perms.get(codename="change_newsletter"),
        news_perms.get(codename="delete_newsletter"),
    ])

    journalist_group, _ = Group.objects.get_or_create(
        name="Journalist"
    )
    journalist_group.permissions.set([
        art_perms.get(codename="add_article"),
        art_perms.get(codename="view_article"),
        art_perms.get(codename="change_article"),
        art_perms.get(codename="delete_article"),
        news_perms.get(codename="add_newsletter"),
        news_perms.get(codename="view_newsletter"),
        news_perms.get(codename="change_newsletter"),
        news_perms.get(codename="delete_newsletter"),
    ])
