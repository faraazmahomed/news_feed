"""App configuration for the News Feed application."""

from django.apps import AppConfig


class NewsFeedConfig(AppConfig):
    """Configure the news_feed app and connect signals."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "news_feed"

    def ready(self) -> None:
        """Import signal handlers on app startup."""
        import news_feed.signals  # noqa: F401
