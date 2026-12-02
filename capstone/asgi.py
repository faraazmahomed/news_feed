"""ASGI configuration for the Capstone project.

Exposes the ASGI callable as a module-level variable named
``application`` for asynchronous web servers.

See https://docs.djangoproject.com/en/6.1/howto/deployment/asgi/
for deployment details.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "capstone.settings")

application = get_asgi_application()
