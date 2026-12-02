"""Django admin registrations for the News Feed application.

Configures admin interfaces and filtering for custom users,
publishers, articles, and newsletters.
"""

from django.contrib import admin
from django.contrib.auth.admin import (
    UserAdmin as BaseUserAdmin,
)
from news_feed.models import (
    Article,
    Newsletter,
    Publisher,
    User,
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin configuration for the custom ``User`` model.

    Extends ``BaseUserAdmin`` with role display and subscription
    management fields.
    """

    list_display = (
        "username",
        "email",
        "role",
        "is_staff",
    )
    list_filter = ("role", "is_staff", "is_active")
    search_fields = (
        "username",
        "email",
        "first_name",
        "last_name",
    )
    ordering = ("username",)
    filter_horizontal = (
        "groups",
        "user_permissions",
        "publisher_subs",
        "journalist_subs",
    )

    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "Role & Subscriptions",
            {
                "fields": (
                    "role",
                    "publisher_subs",
                    "journalist_subs",
                )
            },
        ),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        (
            "Role & Subscriptions",
            {
                "fields": (
                    "role",
                    "publisher_subs",
                    "journalist_subs",
                )
            },
        ),
    )


@admin.register(Publisher)
class PublisherAdmin(admin.ModelAdmin):
    """Admin configuration for ``Publisher`` records."""

    list_display = ("name",)
    search_fields = ("name",)
    filter_horizontal = ("editors", "journalists")


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    """Admin configuration for ``Article`` records."""

    list_display = (
        "title",
        "author",
        "publisher",
        "approved",
        "created_at",
    )
    list_filter = ("approved", "publisher", "created_at")
    search_fields = (
        "title",
        "content",
        "author__username",
    )
    raw_id_fields = ("author", "publisher")


@admin.register(Newsletter)
class NewsletterAdmin(admin.ModelAdmin):
    """Admin configuration for ``Newsletter`` records."""

    list_display = ("title", "author", "created_at")
    list_filter = ("created_at", "author")
    search_fields = (
        "title",
        "description",
        "author__username",
    )
    filter_horizontal = ("articles",)
