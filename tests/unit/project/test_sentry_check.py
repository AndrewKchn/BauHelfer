"""Unit tests: /sentry-check/ fails on purpose for a superuser, is 404 for everyone else (#73).

Spec: docs/specs/error-monitoring.md (R8, D8, D10). Render's free plan has no shell, so the
live check of Sentry is a request to this page. The view is called directly with a made-up
request; users are not saved, no database is needed.
"""

import pytest
from django.contrib.auth.models import AnonymousUser
from django.http import Http404
from django.test import RequestFactory
from django.urls import resolve, reverse

from apps.accounts.models import User

pytestmark = [pytest.mark.story(73)]


def call_check(user):
    """GET the check page as `user`, through the view its URL name resolves to.

    By name, not by path: for an unknown path resolve() raises Resolver404, a kind of
    Http404, and the 404 tests would pass without the page.
    """
    url = reverse("sentry_check")
    request = RequestFactory().get(url)
    request.user = user
    return resolve(url).func(request)


def test_the_check_page_has_its_address():
    """The page is at /sentry-check/, URL name sentry_check (R8).

    1. Reverse the URL name
    2. Expect: /sentry-check/
    """
    assert reverse("sentry_check") == "/sentry-check/"


def test_a_superuser_gets_our_check_error():
    """For a superuser the page raises SentryCheckError, the error Sentry should receive (D10).

    Imported inside the test: before the class existed, an import at the top would have
    stopped the whole file instead of failing this one test.

    1. Open the page as a superuser
    2. Expect: SentryCheckError, not caught by the view
    3. Expect: its text says it is a test, not a bug (the title of the issue in Sentry)
    """
    from config.views import SentryCheckError

    with pytest.raises(SentryCheckError) as raised:
        call_check(User(email="admin@example.com", is_superuser=True, is_staff=True))

    assert str(raised.value) == "Test error from /sentry-check/, not a bug"


@pytest.mark.parametrize(
    "user",
    [
        pytest.param(AnonymousUser(), id="guest"),
        pytest.param(User(email="ivan@example.com"), id="logged-in user"),
        pytest.param(User(email="mod@example.com", is_staff=True), id="staff"),
    ],
)
def test_everyone_else_gets_404(user):
    """For anyone who is not a superuser the page does not exist (D8).

    1. Open the page as a guest, a logged-in user, a staff member who is no superuser
    2. Expect: Http404, not a redirect to the login page, which would show the page exists
    """
    with pytest.raises(Http404):
        call_check(user)
