"""REST API views for News Feed articles and auth."""

from django.contrib.auth import authenticate
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated,
)
from rest_framework.response import Response
from rest_framework.views import APIView
from news_feed.models import Article
from news_feed.permissions import (
    ArticleRolePermission,
    is_journalist_user,
)
from news_feed.serializers import ArticleSerializer


class TokenLoginView(APIView):
    """Authenticate credentials and return an auth token."""

    permission_classes = [AllowAny]

    def post(self, request) -> Response:
        """Issue or fetch token for valid credentials."""
        username = request.data.get("username", "")
        password = request.data.get("password", "")
        user = authenticate(
            request,
            username=username,
            password=password,
        )
        if user is None:
            return Response(
                {"detail": "Invalid credentials."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                "token": token.key,
                "user_id": user.pk,
                "username": user.username,
                "role": getattr(user, "role", None),
            },
            status=status.HTTP_200_OK,
        )


class ArticleListCreateAPIView(APIView):
    """List approved articles or create a new article."""

    permission_classes = [ArticleRolePermission]

    def get(self, request) -> Response:
        """Return all approved articles."""
        articles = Article.objects.filter(
            approved=True
        ).select_related("author", "publisher")
        serializer = ArticleSerializer(
            articles,
            many=True,
            context={"request": request},
        )
        return Response(
            serializer.data, status=status.HTTP_200_OK
        )

    def post(self, request) -> Response:
        """Create an article (journalists only)."""
        if not is_journalist_user(request.user):
            return Response(
                {
                    "detail": (
                        "Only journalists can create "
                        "articles."
                    )
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = ArticleSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        article = serializer.save(author=request.user)
        output = ArticleSerializer(
            article,
            context={"request": request},
        )
        return Response(
            output.data, status=status.HTTP_201_CREATED
        )


class SubscribedArticlesAPIView(APIView):
    """List approved articles from subscribed sources."""

    permission_classes = [IsAuthenticated]

    def get(self, request) -> Response:
        """Return approved articles for subscriptions."""
        user = request.user
        pub_ids = user.publisher_subs.values_list(
            "pk", flat=True
        )
        jour_ids = user.journalist_subs.values_list(
            "pk", flat=True
        )
        articles = (
            Article.objects.filter(
                Q(approved=True)
                & (
                    Q(publisher_id__in=pub_ids)
                    | Q(author_id__in=jour_ids)
                )
            )
            .select_related("author", "publisher")
            .distinct()
        )
        serializer = ArticleSerializer(
            articles,
            many=True,
            context={"request": request},
        )
        return Response(
            serializer.data, status=status.HTTP_200_OK
        )


class ArticleDetailAPIView(APIView):
    """Retrieve, update, or delete a single article."""

    permission_classes = [ArticleRolePermission]

    def _get_authorized_article(
        self, request, pk: int
    ) -> Article:
        """Fetch article and enforce object permissions."""
        article = get_object_or_404(
            Article.objects.select_related(
                "author", "publisher"
            ),
            pk=pk,
        )
        self.check_object_permissions(request, article)
        return article

    def get(self, request, pk: int) -> Response:
        """Retrieve a single article by primary key."""
        article = self._get_authorized_article(request, pk)
        serializer = ArticleSerializer(
            article,
            context={"request": request},
        )
        return Response(
            serializer.data, status=status.HTTP_200_OK
        )

    def put(self, request, pk: int) -> Response:
        """Update an article (editors or owner)."""
        article = self._get_authorized_article(request, pk)
        serializer = ArticleSerializer(
            article,
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        output = ArticleSerializer(
            updated,
            context={"request": request},
        )
        return Response(
            output.data, status=status.HTTP_200_OK
        )

    def delete(self, request, pk: int) -> Response:
        """Delete an article (editors or owner)."""
        article = self._get_authorized_article(request, pk)
        article.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
