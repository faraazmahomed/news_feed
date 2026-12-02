"""App configuration for the News Feed application.

Registers the ``news_feed`` Django app and loads signal handlers when
the application registry is ready.
"""

from django.apps import AppConfig


class NewsFeedConfig(AppConfig):
    """Configure the ``news_feed`` app and connect signals."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "news_feed"

    def ready(self) -> None:
        """Import signal handlers when the app starts up."""
        import news_feed.signals  # noqa: F401
