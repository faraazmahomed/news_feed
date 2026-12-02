<<<<<<< HEAD
#!/usr/bin/env python
"""Command-line utility for administrative tasks in Capstone.

Sets up the default Django settings module and delegates management
commands to ``django.core.management.execute_from_command_line``.
"""

=======
﻿#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
>>>>>>> container
import os
import sys


def main():
<<<<<<< HEAD
    """Run Django administrative tasks from the command line.

    :raises ImportError: If Django is not installed or unavailable on
        ``PYTHONPATH``.
    """
=======
    """Run administrative tasks."""
>>>>>>> container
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
