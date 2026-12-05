#!/usr/bin/env python
"""
Workspace root wrapper for manage.py.
Allows running Django management commands from the project root directory.
"""
import os
import sys

if __name__ == '__main__':
    root_dir = os.path.dirname(os.path.abspath(__file__))
    myproject_dir = os.path.join(root_dir, 'myproject')
    sys.path.insert(0, myproject_dir)
    os.chdir(myproject_dir)

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myproject.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable?"
        ) from exc
    execute_from_command_line(sys.argv)
