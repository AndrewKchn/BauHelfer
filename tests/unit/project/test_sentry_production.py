"""Unit tests: production reports errors to Sentry, nothing else starts it (#73).

Spec: docs/specs/error-monitoring.md (R2-R7, R9). conftest.py replaces `sentry_sdk.init`
with a fake in every test (D9), so loading production.py here only records the options;
nothing reaches Sentry.
"""

import importlib
import re

import pytest
import sentry_sdk
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

# media_env is the autouse fixture of tests/support/production.py; imported, pytest uses it
# here too, so every test starts with the variables set, as on Render.
from tests.support.production import (  # noqa: F401 (fixtures)
    SENTRY_ENV,
    load_production_settings,
    media_env,
)

pytestmark = [pytest.mark.story(73)]


def test_production_starts_sentry_with_the_dsn(sentry_init):
    """Production starts Sentry once, with the DSN from SENTRY_DSN (R2).

    1. Set the variables as on Render; load the production settings
    2. Expect: sentry_sdk.init called once, its dsn the value from the environment
    """
    load_production_settings()

    assert sentry_init.options["dsn"] == SENTRY_ENV["SENTRY_DSN"]


def test_production_does_not_start_without_the_dsn(monkeypatch):
    """Without SENTRY_DSN production stops at start (D2).

    Otherwise a forgotten variable would leave the site without monitoring, unnoticed.

    1. Remove SENTRY_DSN
    2. Load the production settings
    3. Expect: ImproperlyConfigured naming the variable
    """
    monkeypatch.delenv("SENTRY_DSN")

    with pytest.raises(ImproperlyConfigured, match="SENTRY_DSN"):
        load_production_settings()


def test_events_name_the_environment_and_the_deploy(monkeypatch, sentry_init):
    """Events say "production" and the commit Render deployed (R4, D6).

    1. Set RENDER_GIT_COMMIT, as Render does for every deploy
    2. Load the production settings
    3. Expect: environment "production", release the commit
    """
    monkeypatch.setenv("RENDER_GIT_COMMIT", "5325826abc")

    load_production_settings()

    assert sentry_init.options["environment"] == "production"
    assert sentry_init.options["release"] == "5325826abc"


def test_without_a_commit_events_have_no_release(monkeypatch, sentry_init):
    """Outside Render (no RENDER_GIT_COMMIT) the release is left out, not "" (R4).

    1. Remove RENDER_GIT_COMMIT
    2. Load the production settings
    3. Expect: release None, so the SDK does not group events under an empty release
    """
    monkeypatch.delenv("RENDER_GIT_COMMIT", raising=False)

    load_production_settings()

    assert sentry_init.options["release"] is None


def test_every_request_is_traced(sentry_init):
    """Tracing is on for every request (R5, D5).

    1. Load the production settings
    2. Expect: traces_sample_rate 1.0
    """
    load_production_settings()

    assert sentry_init.options["traces_sample_rate"] == 1.0


def test_production_passes_only_the_agreed_options(sentry_init):
    """No other option, so the SDK's default data collection is kept (R6, D3).

    The switch that turns personal data off is the `data_collection` option of D3; adding
    it, or any other option, is a decision for the spec first.

    1. Load the production settings
    2. Expect: exactly dsn, environment, release and traces_sample_rate
    """
    load_production_settings()

    assert set(sentry_init.options) == {
        "dsn",
        "environment",
        "release",
        "traces_sample_rate",
    }


def test_local_settings_never_start_sentry(sentry_init):
    """base.py and local.py, which runserver, pytest and CI use, never start Sentry (R3).

    1. Load base.py and local.py fresh
    2. Expect: sentry_sdk.init never called
    """
    from config.settings import base, local

    importlib.reload(base)
    importlib.reload(local)

    assert sentry_init.calls == []


def test_render_asks_for_the_dsn():
    """render.yaml lists SENTRY_DSN; Render asks for its value (R7).

    1. Read render.yaml
    2. Expect: the variable followed by "sync: false" (set in the dashboard, never in git)
    """
    text = (settings.BASE_DIR / "render.yaml").read_text()

    assert re.search(r"key: SENTRY_DSN\s+sync: false", text)


def test_no_test_starts_the_real_sdk(sentry_init):
    """In every test sentry_sdk.init is conftest's fake (R9, D9).

    1. Look at sentry_sdk.init inside a test
    2. Expect: it is the fake that only records calls
    """
    assert sentry_sdk.init is sentry_init
