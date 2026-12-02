"""WSGI configuration for the Capstone project.

Exposes the WSGI callable as a module-level variable named
``application`` for WSGI-compatible web servers.

See https://docs.djangoproject.com/en/6.1/howto/deployment/wsgi/
for deployment details.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "capstone.settings")

application = get_wsgi_application()
