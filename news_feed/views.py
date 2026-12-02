"""Views and webhook endpoints for the News Feed application.

Handles reader registration, article listing/creation/review/approval,
newsletter listing/creation, and incoming approved-article webhooks.
"""

import json
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import (
    login_required,
    permission_required,
)
from django.core.exceptions import PermissionDenied
from django.http import (
    HttpRequest,
    HttpResponse,
    JsonResponse,
)
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from news_feed.forms import (
    ArticleForm,
    NewsletterForm,
    ReaderRegistrationForm,
)
from news_feed.models import Article, Newsletter


def is_editor(user) -> bool:
    """Return ``True`` if ``user`` has the Editor role or group.

    :param user: User instance to check.
    :type user: django.contrib.auth.models.AbstractUser
    :return: Whether the user is an authenticated editor.
    :rtype: bool
    """
    if not user.is_authenticated:
        return False
    user_model = get_user_model()
    has_role = (
        getattr(user, "role", None)
        == user_model.Role.EDITOR
    )
    in_group = user.groups.filter(name="Editor").exists()
    return has_role or in_group


def register_reader(
    request: HttpRequest,
) -> HttpResponse:
    """Register a new reader account and sign the user in.

    :param request: Incoming HTTP request.
    :type request: django.http.HttpRequest
    :return: Redirect to the article list or rendered form response.
    :rtype: django.http.HttpResponse
    """
    if request.method == "POST":
        form = ReaderRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("news_feed:article_list")
    else:
        form = ReaderRegistrationForm()
    return render(
        request,
        "news_feed/register.html",
        {"form": form},
    )


@login_required
@permission_required(
    "news_feed.view_article",
    raise_exception=True,
)
def article_list(
    request: HttpRequest,
) -> HttpResponse:
    """Display approved articles or all articles for editors/managers.

    :param request: Incoming HTTP request.
    :type request: django.http.HttpRequest
    :return: Rendered article list page response.
    :rtype: django.http.HttpResponse
    """
    user = request.user
    can_manage = is_editor(user) or user.has_perm(
        "news_feed.change_article"
    )
    if can_manage:
        articles = Article.objects.select_related(
            "author",
            "publisher",
        )
    else:
        articles = Article.objects.filter(
            approved=True
        ).select_related("author", "publisher")
    return render(
        request,
        "news_feed/article_list.html",
        {
            "articles": articles,
            "can_review": is_editor(user),
        },
    )


@login_required
@permission_required(
    "news_feed.add_article",
    raise_exception=True,
)
def article_create(
    request: HttpRequest,
) -> HttpResponse:
    """Create a new article authored by the current user.

    :param request: Incoming HTTP request.
    :type request: django.http.HttpRequest
    :return: Redirect to the article list or rendered form response.
    :rtype: django.http.HttpResponse
    """
    if request.method == "POST":
        form = ArticleForm(request.POST)
        if form.is_valid():
            article = form.save(commit=False)
            article.author = request.user
            article.save()
            return redirect("news_feed:article_list")
    else:
        form = ArticleForm()
    return render(
        request,
        "news_feed/article_form.html",
        {"form": form},
    )


@login_required
def article_review_list(
    request: HttpRequest,
) -> HttpResponse:
    """Display pending and all articles for editor review.

    :param request: Incoming HTTP request.
    :type request: django.http.HttpRequest
    :return: Rendered review queue page response.
    :rtype: django.http.HttpResponse
    :raises django.core.exceptions.PermissionDenied: If the user is
        not an editor.
    """
    if not is_editor(request.user):
        raise PermissionDenied("Editor access required.")
    pending = Article.objects.filter(
        approved=False
    ).select_related("author", "publisher")
    all_articles = Article.objects.select_related(
        "author",
        "publisher",
    )
    return render(
        request,
        "news_feed/article_review.html",
        {
            "pending_articles": pending,
            "all_articles": all_articles,
            "can_review": True,
        },
    )


@login_required
@require_POST
def article_approve(
    request: HttpRequest, pk: int
) -> HttpResponse:
    """Approve a pending article and trigger post-save notifications.

    :param request: Incoming POST request.
    :type request: django.http.HttpRequest
    :param pk: Primary key of the article to approve.
    :type pk: int
    :return: Redirect to the review list or article list.
    :rtype: django.http.HttpResponse
    :raises django.core.exceptions.PermissionDenied: If the user is
        not an editor.
    """
    if not is_editor(request.user):
        raise PermissionDenied("Editor access required.")
    article = get_object_or_404(Article, pk=pk)
    if not article.approved:
        article.approved = True
        article.save()
    next_view = request.POST.get("next")
    if next_view == "article_list":
        return redirect("news_feed:article_list")
    return redirect("news_feed:article_review")


@login_required
@permission_required(
    "news_feed.view_newsletter",
    raise_exception=True,
)
def newsletter_list(
    request: HttpRequest,
) -> HttpResponse:
    """Display available curated newsletters.

    :param request: Incoming HTTP request.
    :type request: django.http.HttpRequest
    :return: Rendered newsletter list page response.
    :rtype: django.http.HttpResponse
    """
    newsletters = Newsletter.objects.select_related(
        "author"
    ).prefetch_related("articles")
    return render(
        request,
        "news_feed/newsletter_list.html",
        {
            "newsletters": newsletters,
            "can_review": is_editor(request.user),
        },
    )


@login_required
@permission_required(
    "news_feed.add_newsletter",
    raise_exception=True,
)
def newsletter_create(
    request: HttpRequest,
) -> HttpResponse:
    """Create a new curated newsletter for the current user.

    :param request: Incoming HTTP request.
    :type request: django.http.HttpRequest
    :return: Redirect to newsletter list or rendered form response.
    :rtype: django.http.HttpResponse
    """
    if request.method == "POST":
        form = NewsletterForm(request.POST)
        if form.is_valid():
            newsletter = form.save(commit=False)
            newsletter.author = request.user
            newsletter.save()
            form.save_m2m()
            return redirect("news_feed:newsletter_list")
    else:
        form = NewsletterForm()
    return render(
        request,
        "news_feed/newsletter_form.html",
        {"form": "form},
    )


@csrf_exempt
@require_POST
def approved_article_api(
    request: HttpRequest,
) -> JsonResponse:
    """Receive a POST webhook payload for an approved article.

    :param request: Incoming POST request with JSON body.
    :type request: django.http.HttpRequest
    :return: JSON acknowledgment or 400 error on invalid JSON.
    :rtype: django.http.JsonResponse
    """
    try:
        raw = request.body.decode("utf-8")
        data = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse(
            {"error": "Invalid JSON payload."},
            status=400,
        )
    return JsonResponse(
        {
            "status": "received",
            "title": data.get("title", ""),
        },
        status=201,
    )
