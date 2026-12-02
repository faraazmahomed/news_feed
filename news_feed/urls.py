"""URL routes for the News Feed application.

Maps HTML views for registration, articles, and newsletters alongside
token and article REST API endpoints.
"""

from django.urls import path
from news_feed import api_views, views

app_name = "news_feed"

urlpatterns = [
    path(
        "register/",
        views.register_reader,
        name="register",
    ),
    path(
        "",
        views.article_list,
        name="article_list",
    ),
    path(
        "articles/new/",
        views.article_create,
        name="article_create",
    ),
    path(
        "articles/review/",
        views.article_review_list,
        name="article_review",
    ),
    path(
        "articles/<int:pk>/approve/",
        views.article_approve,
        name="article_approve",
    ),
    path(
        "newsletters/",
        views.newsletter_list,
        name="newsletter_list",
    ),
    path(
        "newsletters/new/",
        views.newsletter_create,
        name="newsletter_create",
    ),
    path(
        "api/approved/",
        views.approved_article_api,
        name="api_approved",
    ),
    path(
        "api/token/",
        api_views.TokenLoginView.as_view(),
        name="api_token",
    ),
    path(
        "api/articles/",
        api_views.ArticleListCreateAPIView.as_view(),
        name="api_article_list_create",
    ),
    path(
        "api/articles/subscribed/",
        api_views.SubscribedArticlesAPIView.as_view(),
        name="api_articles_subscribed",
    ),
    path(
        "api/articles/<int:pk>/",
        api_views.ArticleDetailAPIView.as_view(),
        name="api_article_detail",
    ),
]
