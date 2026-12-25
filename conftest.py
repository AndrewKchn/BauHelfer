"""Pytest setup shared by all tests in the project."""

import pytest
import sentry_sdk
from django.core.cache import cache
from django.utils import translation

from tests.support.sentry import FakeSentryInit

pytest_plugins = [
    # runs pytest inside a test, used by tests/integration/project/test_story_labels_plugin.py
    "pytester",
    "tests.support.story_labels",  # Allure labels by story + every test needs a story and docstring
]


@pytest.fixture(autouse=True)
def fast_password_hasher(settings):
    """Hash test passwords with one MD5 round instead of a million PBKDF2 rounds (#14).

    The real hasher is slow on purpose (~0.7 s per password) to make stolen hashes hard to
    guess; every create_user and login in a test paid that. Test passwords protect nothing.
    `settings` puts the real value back after each test; the site never reads this file.
    tests/unit/project/test_deploy.py checks that production still uses PBKDF2.
    """
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@pytest.fixture(autouse=True)
def language_reset_after_test():
    """After each test, go back to the default language (#132, found by the 404 test).

    LocaleMiddleware turns on the request's language for the whole thread, and Django
    never turns it off after the answer: a test that opens a page in German left German
    on for the next one, and a form label there came out as "Warum ist das ein Fehler?".
    """
    yield
    translation.deactivate()


@pytest.fixture(autouse=True)
def in_memory_file_storage(settings):
    """Keep uploaded files in memory: no test writes to media/ or reaches the network (#64).

    Only "default" (uploads) is replaced; "staticfiles" stays, so CSS and JS still work.
    Changing the setting makes Django drop its cached storage, so default_storage and every
    FileField use the new one; each test starts with an empty store.
    """
    settings.STORAGES = {
        **settings.STORAGES,
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    }


@pytest.fixture(autouse=True)
def empty_cache():
    """Start every test with an empty cache (#91, docs/specs/rate-limits.md D11).

    The login and email counters live in Django's cache, which is the memory of the test
    process: five failed logins in one test would block the same address in the next one.
    """
    cache.clear()


@pytest.fixture(autouse=True)
def sentry_init(monkeypatch):
    """Replace `sentry_sdk.init` with a fake in every test (#73, error-monitoring.md D9).

    Any test may load production.py (some reload it after they ran), and the real init
    would patch Django for every later test and send events. A test that asks for this
    fixture reads the options production passed: `sentry_init.options`.
    """
    fake = FakeSentryInit()
    monkeypatch.setattr(sentry_sdk, "init", fake)
    return fake
