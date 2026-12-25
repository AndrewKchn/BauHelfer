"""production.py loaded as on Render, with the variables Render sets (#64, #27, #31, #137).

Moved here from test_deploy.py and test_request_logging_setup.py (#172). `media_env` is
autouse: a test file that imports it gets the variables for every test.
"""

import importlib
import sys

import pytest

# The photo storage variables production requires (#64, docs/specs/job-photos.md R34).
# Made-up values in the shape Supabase shows them; not a real project or key.
MEDIA_ENV = {
    "MEDIA_S3_ENDPOINT_URL": "https://abcdref.storage.supabase.co/storage/v1/s3",
    "MEDIA_S3_REGION": "eu-central-1",
    "MEDIA_S3_ACCESS_KEY_ID": "test-access-key-id",
    "MEDIA_S3_SECRET_ACCESS_KEY": "test-secret-access-key",
    "MEDIA_S3_BUCKET": "job-photos",
    "MEDIA_PUBLIC_URL": "abcdref.supabase.co/storage/v1/object/public/job-photos",
}


# The email variables production requires (#27, docs/specs/notifications.md R15, R17).
# Made-up values; a real Brevo key starts with "xkeysib-" too.
EMAIL_ENV = {
    "BREVO_API_KEY": "xkeysib-test-key",
    "DEFAULT_FROM_EMAIL": "BauHelfer <bauhelfer.test@gmail.com>",
}


# The Claude API key for translating user texts (#31, docs/specs/ai-translation.md R9).
# Made-up; a real one starts with "sk-ant-" too.
TRANSLATION_ENV = {"ANTHROPIC_API_KEY": "sk-ant-test-key"}


# Sentry's address for our project (#73, docs/specs/error-monitoring.md R2). Made-up, in the
# shape of an EU one; conftest.py's fake init never sends anything to it.
SENTRY_ENV = {"SENTRY_DSN": "https://publickey@o0.ingest.de.sentry.io/0"}


# Everything production.py requires besides SECRET_KEY and DATABASE_URL (CI sets those).
# Every fixture that loads production settings sets these: locally .env may hide a missing
# one, CI has no .env.
PRODUCTION_ENV = {**MEDIA_ENV, **EMAIL_ENV, **TRANSLATION_ENV, **SENTRY_ENV}


@pytest.fixture(autouse=True)
def media_env(monkeypatch):
    """Set the variables production.py requires, as Render does, so it can load.

    The photo storage (#64), since #27 the email ones, since #31 the Claude API key, since
    #73 the Sentry DSN. The name stayed from #64: other test files import the fixture by it.
    """
    for name, value in PRODUCTION_ENV.items():
        monkeypatch.setenv(name, value)


def load_production_settings():
    """Run production.py once, fresh, so it sees the environment set by the test.

    Reloaded if an earlier test imported it, imported otherwise: an import followed by a
    reload would run it twice and start Sentry twice (#73).
    """
    name = "config.settings.production"
    if name in sys.modules:
        return importlib.reload(sys.modules[name])
    return importlib.import_module(name)


@pytest.fixture
def production(monkeypatch):
    """production.py loaded fresh, with the variables Render sets (photos #64, email #27)."""
    for name, value in PRODUCTION_ENV.items():
        monkeypatch.setenv(name, value)
    return load_production_settings()
