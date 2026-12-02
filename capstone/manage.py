#!/usr/bin/env python
"""Command-line utility for administrative tasks in Capstone."""

import os
import sys


def main():
    """Execute Django administrative commands from the CLI.

    Sets the default Django settings module and passes command-line
    arguments to Django's management runner.

    :raises ImportError: If Django is not installed or cannot be
        imported on ``PYTHONPATH``.
    """
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "capstone.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()