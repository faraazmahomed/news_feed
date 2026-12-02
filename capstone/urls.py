"""Root URL configuration for the Capstone project.

Maps the Django admin interface and delegates application routes to
``news_feed.urls``.
"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("news_feed.urls")),
]
