"""Models for the News Feed application."""

from django.contrib.auth.models import (
    AbstractUser,
    Group,
    Permission,
)
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import models


class User(AbstractUser):
    """Custom user model with role, subs, and groups."""

    class Role(models.TextChoices):
        """Available user roles in the application."""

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
        """Return publisher subs for readers only."""
        if self.role != self.Role.READER:
            return None
        return self.publisher_subs.all()

    def get_journalist_subscriptions(self):
        """Return journalist subs for readers only."""
        if self.role != self.Role.READER:
            return None
        return self.journalist_subs.all()

    def get_independent_articles(self):
        """Return independent articles for journalists."""
        if self.role != self.Role.JOURNALIST:
            return None
        return self.articles.filter(publisher__isnull=True)

    def get_independent_newsletters(self):
        """Return independent newsletters for journalists."""
        if self.role != self.Role.JOURNALIST:
            return None
        return self.newsletters.filter(
            articles__publisher__isnull=True
        ).distinct()

    def apply_role_rules(self) -> None:
        """Clear subscriptions when user is not a reader."""
        if not self.pk:
            return
        if self.role != self.Role.READER:
            self.publisher_subs.clear()
            self.journalist_subs.clear()

    def sync_role_group(self) -> None:
        """Assign user to the group matching their role."""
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
        """Save user, apply role rules, and sync group."""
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
        """Metadata options for Publisher."""

        ordering = ["name"]

    def __str__(self) -> str:
        """Return the publisher name."""
        return self.name


class Article(models.Model):
    """Represents a news article by author/publisher."""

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
        """Metadata options for Article."""

        ordering = ["-created_at"]
        permissions = [
            ("can_approve_article", "Can approve articles"),
        ]

    def clean(self) -> None:
        """Ensure article links to journalist or publisher."""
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
        """Validate and save the article instance."""
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        """Return the article title."""
        return self.title


class Newsletter(models.Model):
    """Curated collection of articles by a journalist."""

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
        """Metadata options for Newsletter."""

        ordering = ["-created_at"]

    def __str__(self) -> str:
        """Return the newsletter title."""
        return self.title


def ensure_role_permissions() -> None:
    """Create role groups and assign model permissions."""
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
