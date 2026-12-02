"""Django signals and notifications for article approvals.

Tracks article approval state transitions, dispatches ``article_approved``,
emails subscribers, and posts payloads to the internal API endpoint.
"""

import requests
from django.conf import settings
from django.core.mail import send_mail
from django.db.models.signals import post_save, pre_save
from django.dispatch import Signal, receiver

article_approved = Signal()


def _collect_subscriber_emails(article) -> list[str]:
    """Collect unique subscriber email addresses for an article.

    Gathers non-empty emails from readers subscribed to the article's
    publisher or following its author.

    :param article: Approved ``Article`` instance.
    :type article: news_feed.models.Article
    :return: Sorted list of unique recipient email addresses.
    :rtype: list[str]
    """
    emails = set()
    if article.publisher_id:
        pub_subs = (
            article.publisher.reader_subscribers.exclude(
                email=""
            )
        )
        emails.update(
            pub_subs.values_list("email", flat=True)
        )
    if article.author_id:
        author_subs = (
            article.author.reader_followers.exclude(
                email=""
            )
        )
        emails.update(
            author_subs.values_list("email", flat=True)
        )
    return sorted(emails)


@receiver(
    pre_save,
    sender="news_feed.Article",
    dispatch_uid="news_feed.capture_previous_approval",
)
def capture_previous_approval(
    sender, instance, **kwargs
) -> None:
    """Record prior approval state before saving an article.

    :param sender: Model class sending the signal.
    :type sender: type[news_feed.models.Article]
    :param instance: ``Article`` instance being saved.
    :type instance: news_feed.models.Article
    :param kwargs: Additional signal keyword arguments.
    """
    instance._approval_notified = False
    if not instance.pk:
        instance._was_approved = False
        return
    try:
        old = sender.objects.get(pk=instance.pk)
        instance._was_approved = old.approved
    except sender.DoesNotExist:
        instance._was_approved = False


@receiver(
    post_save,
    sender="news_feed.Article",
    dispatch_uid="news_feed.handle_article_post_save",
)
def handle_article_post_save(
    sender, instance, created, **kwargs
) -> None:
    """Emit ``article_approved`` when an article transitions to approved.

    :param sender: Model class sending the signal.
    :type sender: type[news_feed.models.Article]
    :param instance: Saved ``Article`` instance.
    :type instance: news_feed.models.Article
    :param created: Whether the instance was newly created.
    :type created: bool
    :param kwargs: Additional signal keyword arguments.
    """
    was_approved = getattr(
        instance, "_was_approved", False
    )
    already_notified = getattr(
        instance, "_approval_notified", False
    )
    if (
        instance.approved
        and not was_approved
        and not already_notified
    ):
        instance._approval_notified = True
        article_approved.send(
            sender=sender, article=instance
        )


@receiver(
    article_approved,
    dispatch_uid="news_feed.notify_subscribers_and_api",
)
def notify_subscribers_and_api(
    sender, article, **kwargs
) -> None:
    """Notify subscribers by email and POST article data to the API.

    :param sender: Signal sender object or class.
    :param article: Newly approved ``Article`` instance.
    :type article: news_feed.models.Article
    :param kwargs: Additional signal keyword arguments.
    """
    recipients = _collect_subscriber_emails(article)
    if recipients:
        send_mail(
            subject=f"Approved Article: {article.title}",
            message=article.content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=recipients,
            fail_silently=True,
        )

    default_url = "http://127.0.0.1:8000"
    base_url = getattr(
        settings, "SITE_BASE_URL", default_url
    )
    publisher_name = (
        article.publisher.name
        if article.publisher
        else None
    )
    payload = {
        "id": article.pk,
        "title": article.title,
        "content": article.content,
        "author": article.author.username,
        "publisher": publisher_name,
    }
    try:
        requests.post(
            f"{base_url}/api/approved/",
            json=payload,
            timeout=5,
        )
    except requests.RequestException:
        pass
