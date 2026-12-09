"""Fixtures for every chat test (#35): pytest finds this file by its name.

They live in tests/support/chat.py (#172). test_models.py defines its own employer and
worker; a fixture in a test file wins over one here.
"""

from tests.support.chat import application, employer, frozen_now, worker  # noqa: F401
