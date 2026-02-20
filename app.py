#!/usr/bin/env python3
"""Local development server runner for the Django app."""

import os
import sys

if __name__ == '__main__':
    path = os.path.dirname(os.path.abspath(__file__))
    if path not in sys.path:
        sys.path.insert(0, path)

    os.environ.setdefault('DEBUG', 'True')
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'topowerpoint.settings')

    try:
        from django.core.management import execute_from_command_line
        execute_from_command_line([sys.argv[0], 'runserver'])
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Please activate the virtual environment first:\n"
            "  source venv/bin/activate\n"
            "  or use: venv/bin/python app.py"
        ) from exc
