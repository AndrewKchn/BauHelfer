"""Integration tests: /sentry-check/ through the whole request path (#73, error-monitoring.md).

Spec: R8, D8, D10. With DEBUG off, as on Render. Sentry's Django integration listens to Django's
`got_request_exception` signal, so the superuser test checks that the signal fires with our
SentryCheckError: the point where production hands the error to Sentry.
"""

import sys

import pytest
from django.contrib.auth import get_user_model
from django.core.signals import got_request_exception
from pytest_django.asserts import assertTemplateUsed

from tests.support.factories import confirmed, make_worker
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(73)]


@pytest.fixture(autouse=True)
def debug_off(settings):
    """As on Render: only with DEBUG off does Django show 404.html and 500.html."""
    settings.DEBUG = False


@pytest.fixture
def as_superuser():
    admin = get_user_model().objects.create_superuser(
        email="admin@example.com", password="x"
    )
    return Visitor(admin)


@pytest.fixture
def raised_errors():
    """The exceptions Django reports through got_request_exception during the test."""
    errors = []

    def receiver(sender, request, **kwargs):
        errors.append(sys.exc_info()[1])

    got_request_exception.connect(receiver)
    yield errors
    got_request_exception.disconnect(receiver)


def test_a_superuser_gets_the_500_page_and_django_reports_the_error(
    as_superuser, raised_errors
):
    """For a superuser the check fails as a real bug would: 500 page, error reported.

    1. Log in as a superuser; let the test client answer instead of raising, as gunicorn does
    2. Open /sentry-check/
    3. Expect: status 500 with our 500.html
    4. Expect: got_request_exception fired once with our SentryCheckError (what Sentry hears)
    """
    as_superuser.client.raise_request_exception = False

    response = as_superuser.get("sentry_check")

    assert response.status_code == 500
    assertTemplateUsed(response, "500.html")
    from config.views import SentryCheckError  # inside: see the unit test of the view

    assert [type(error) for error in raised_errors] == [SentryCheckError]


@pytest.mark.parametrize("who", ["guest", "worker"])
def test_others_get_our_404_page(who, raised_errors):
    """A guest or a logged-in worker gets the ordinary 404 page, and nothing is reported.

    1. Open /sentry-check/ as a guest, then as a logged-in worker
    2. Expect: status 404 with our 404.html, no redirect to the login page
    3. Expect: no error reported, so nobody else can send events to Sentry
    """
    user = confirmed(make_worker()) if who == "worker" else None

    response = Visitor(user).get("sentry_check")

    assert response.status_code == 404
    assertTemplateUsed(response, "404.html")
    assert raised_errors == []
