"""Unit tests: the landing page at `/` and the job list at `/jobs/` (#84, iteration 3).

docs/specs/branding.md D22 (the hero photo file), D24 (URL names), D3 and D26 (a logged-in
user is sent on to the job list). No database: the view is called with a request made by
hand, and the users are never saved.
"""

import pytest
from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory
from django.urls import resolve, reverse
from PIL import Image

from apps.accounts.models import User
from apps.jobs.views import JobListView

pytestmark = [pytest.mark.story(84)]

HERO = settings.BASE_DIR / "static" / "img" / "hero.webp"


def test_hero_photo_is_a_small_webp():
    """The hero photo is one WebP, 1024 px wide, at most 200 KB.

    1. Open static/img/hero.webp
    2. Expect: the file is a WebP, 1024 px wide, and not larger than 200 KB
    """
    assert HERO.is_file(), "static/img/hero.webp is missing"
    with Image.open(HERO) as image:
        assert image.format == "WEBP"
        assert image.width == 1024
    assert HERO.stat().st_size <= 200 * 1024


def test_job_list_keeps_its_name_at_jobs():
    """The job list keeps the URL name "home" and lives at /jobs/.

    1. Build the URL of "home"
    2. Resolve /jobs/
    3. Expect: "home" is /jobs/, and /jobs/ is the job list view
    """
    assert reverse("home") == "/jobs/"
    assert resolve("/jobs/").func.view_class is JobListView


def test_landing_page_is_at_the_root():
    """The landing page has the URL name "landing" and lives at /.

    1. Build the URL of "landing"
    2. Expect: it is /
    """
    assert reverse("landing") == "/"


def call_root(user):
    """Call the view of / for the given user, without the server."""
    request = RequestFactory().get("/")
    request.user = user
    return resolve("/").func(request)


def test_guest_gets_the_landing_page():
    """A guest who opens / gets the landing page.

    1. Open / as a guest
    2. Expect: status 200, rendered from jobs/landing.html
    """
    assert resolve("/").url_name == "landing"

    response = call_root(AnonymousUser())

    assert response.status_code == 200
    assert "jobs/landing.html" in response.template_name


@pytest.mark.parametrize("role", [User.Role.WORKER, User.Role.EMPLOYER, ""])
def test_logged_in_user_goes_on_to_the_job_list(role):
    """A logged-in user who opens / is sent on to the job list with a 302.

    1. Open / as a worker, an employer, or a user who has not picked a role yet
    2. Expect: a temporary redirect (302) to /jobs/
    """
    assert resolve("/").url_name == "landing"

    response = call_root(User(email="someone@example.com", role=role))

    assert response.status_code == 302
    assert response.url == "/jobs/"
