"""Automated API and model test suite for the News Feed app.

Tests role group assignment, subscription rules, newsletters,
approval notifications, and REST API permissions.
"""

from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from news_feed.models import (
    Article,
    Newsletter,
    Publisher,
    ensure_role_permissions,
)

User = get_user_model()


class NewsFeedSuiteTests(APITestCase):
    """Test suite covering roles, signals, and News Feed API endpoints."""

    def setUp(self) -> None:
        """Set up role groups, test users, publishers, and articles."""
        ensure_role_permissions()
        self.pwd = "Password123!"
        self.pub_sub = Publisher.objects.create(
            name="Subscribed Press"
        )
        self.pub_other = Publisher.objects.create(
            name="Other Press"
        )

        self.reader = User.objects.create_user(
            username="reader_u",
            password=self.pwd,
            email="reader_u@example.com",
            role=User.Role.READER,
        )
        self.reader.publisher_subs.add(self.pub_sub)

        self.journo = User.objects.create_user(
            username="journo_u",
            password=self.pwd,
            email="journo_u@example.com",
            role=User.Role.JOURNALIST,
        )
        self.editor = User.objects.create_user(
            username="editor_u",
            password=self.pwd,
            email="editor_u@example.com",
            role=User.Role.EDITOR,
        )

        self.sub_article = Article.objects.create(
            title="Subscribed Story",
            content="Reader subscribed content.",
            author=self.journo,
            publisher=self.pub_sub,
            approved=True,
        )
        self.other_article = Article.objects.create(
            title="Other Story",
            content="Unsubscribed content.",
            author=self.journo,
            publisher=self.pub_other,
            approved=True,
        )
        self.pending_article = Article.objects.create(
            title="Pending Story",
            content="Waiting for approval.",
            author=self.journo,
            publisher=self.pub_sub,
            approved=False,
        )

    def _authenticate_as(self, user: User) -> None:
        """Authenticate the test client with a token for ``user``.

        :param user: User account to log in as.
        :type user: django.contrib.auth.models.AbstractUser
        """
        url = reverse("news_feed:api_token")
        resp = self.client.post(
            url,
            {
                "username": user.username,
                "password": self.pwd,
            },
            format="json",
        )
        self.assertEqual(
            resp.status_code, status.HTTP_200_OK
        )
        token = resp.data["token"]
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Token {token}"
        )

    def test_roles_subs_and_newsletters(self) -> None:
        """Verify role groups, subscriptions, role rules, and newsletters."""
        self.assertTrue(
            self.reader.groups.filter(
                name="Reader"
            ).exists()
        )
        self.assertTrue(
            self.journo.groups.filter(
                name="Journalist"
            ).exists()
        )
        self.assertTrue(
            self.editor.groups.filter(
                name="Editor"
            ).exists()
        )
        self.assertEqual(
            list(
                self.reader.get_publisher_subscriptions()
            ),
            [self.pub_sub],
        )

        ind_art = Article.objects.create(
            title="Solo Report",
            content="Independent article.",
            author=self.journo,
            approved=True,
        )
        self.assertEqual(
            list(self.journo.get_independent_articles()),
            [ind_art],
        )

        newsletter = Newsletter.objects.create(
            title="Morning Briefing",
            description="Selected articles.",
            author=self.journo,
        )
        newsletter.articles.add(ind_art, self.sub_article)
        self.assertEqual(newsletter.articles.count(), 2)
        self.assertIn(
            newsletter,
            self.journo.get_independent_newsletters(),
        )

        self.reader.role = User.Role.JOURNALIST
        self.reader.save()
        self.assertEqual(
            self.reader.publisher_subs.count(), 0
        )
        self.assertIsNone(
            self.reader.get_publisher_subscriptions()
        )

    @override_settings(
        EMAIL_BACKEND=(
            "django.core.mail.backends.locmem."
            "EmailBackend"
        )
    )
    @patch("news_feed.signals.requests.post")
    def test_approval_signal_emails_and_webhook(
        self, mock_post
    ) -> None:
        """Verify article approval emails subscribers and POSTs webhook.

        :param mock_post: Mocked ``requests.post`` callable.
        :type mock_post: unittest.mock.MagicMock
        """
        mail.outbox.clear()
        mock_post.return_value.status_code = 201
        self.pending_article.approved = True
        self.pending_article.save()

        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(
            "reader_u@example.com", mail.outbox[0].to
        )
        self.assertEqual(mock_post.call_count, 1)
        args, kwargs = mock_post.call_args
        self.assertTrue(args[0].endswith("/api/approved/"))
        self.assertEqual(
            kwargs["json"]["title"], "Pending Story"
        )

    def test_api_auth_reader_and_journo_create(
        self,
    ) -> None:
        """Verify API authentication, feeds, and article creation rules."""
        list_url = reverse(
            "news_feed:api_article_list_create"
        )
        unauth_resp = self.client.get(list_url)
        self.assertIn(
            unauth_resp.status_code,
            [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
            ],
        )

        self._authenticate_as(self.reader)
        sub_url = reverse(
            "news_feed:api_articles_subscribed"
        )
        sub_resp = self.client.get(sub_url)
        self.assertEqual(
            sub_resp.status_code, status.HTTP_200_OK
        )
        self.assertEqual(
            [item["title"] for item in sub_resp.data],
            ["Subscribed Story"],
        )

        reader_post = self.client.post(
            list_url,
            {
                "title": "Blocked Post",
                "content": "No permission.",
                "publisher": self.pub_sub.pk,
            },
            format="json",
        )
        self.assertEqual(
            reader_post.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self._authenticate_as(self.journo)
        journo_post = self.client.post(
            list_url,
            {
                "title": "Draft Story",
                "content": "Needs editor sign-off.",
                "publisher": self.pub_sub.pk,
            },
            format="json",
        )
        self.assertEqual(
            journo_post.status_code,
            status.HTTP_201_CREATED,
        )
        self.assertFalse(journo_post.data["approved"])

        self_approve = self.client.post(
            list_url,
            {
                "title": "Self Approved",
                "content": "Disallowed.",
                "publisher": self.pub_sub.pk,
                "approved": True,
            },
            format="json",
        )
        self.assertEqual(
            self_approve.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    @patch("news_feed.signals.requests.post")
    def test_editor_approves_and_deletes_article(
        self, mock_post
    ) -> None:
        """Verify an editor can approve and delete an article via API.

        :param mock_post: Mocked ``requests.post`` callable.
        :type mock_post: unittest.mock.MagicMock
        """
        mock_post.return_value.status_code = 201
        self._authenticate_as(self.editor)
        detail_url = reverse(
            "news_feed:api_article_detail",
            kwargs={"pk": self.pending_article.pk},
        )
        put_resp = self.client.put(
            detail_url,
            {
                "title": self.pending_article.title,
                "content": self.pending_article.content,
                "publisher": self.pub_sub.pk,
                "approved": True,
            },
            format="json",
        )
        self.assertEqual(
            put_resp.status_code, status.HTTP_200_OK
        )
        self.assertTrue(put_resp.data["approved"])

        del_resp = self.client.delete(detail_url)
        self.assertEqual(
            del_resp.status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertFalse(
            Article.objects.filter(
                pk=self.pending_article.pk
            ).exists()
        )
