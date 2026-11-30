"""
conftest.py - Shared pytest setup for the Back End unit tests.

The Back End modules import each other by plain name (e.g. "from models import ..."),
so the backend/ folder is put on the import path here. This lets the tests run the same
way from PyCharm, VS Code or a terminal.
"""

import os
import sys

import pytest

BACKEND_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS_FOLDER = os.path.dirname(os.path.abspath(__file__))
for folder in (BACKEND_FOLDER, TESTS_FOLDER):
    if folder not in sys.path:
        sys.path.insert(0, folder)

from error_logger import ErrorLogger  # noqa: E402  (needs the path set above)


@pytest.fixture
def logger():
    """A real ErrorLogger; tests read what it prints with pytest's capsys fixture."""
    return ErrorLogger()
