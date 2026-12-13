"""Integration tests: downloading one's data through the Django test client (#44).

Spec: docs/specs/account-deletion.md, iteration 1 (D7-D9). What goes into the file is in
tests/unit/accounts/test_export.py; here the page: who gets it, how it is sent, the link.
"""

import json

import pytest
from django.urls import reverse
from django.utils import timezone
from pytest_django.asserts import assertContains, assertRedirects

from tests.support.factories import make_employer, make_job, make_worker
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(44)]


@pytest.fixture
def employer():
    """Anna, an employer with a job in Sendling."""
    user = make_employer("anna@example.com")
    make_job(user, address="Lindwurmstraße 1")
    return user


@pytest.fixture
def as_employer(employer):
    """A browser logged in as Anna."""
    return Visitor(employer)


def test_guest_is_sent_to_login():
    """The export is only for a logged-in user (D8).

    1. A guest opens /accounts/export/
    2. Expect: a redirect to the login page, back to the export after it
    """
    url = reverse("data_export")

    response = Visitor().get("data_export")

    assertRedirects(response, f"{reverse('login')}?next={url}")


def test_file_is_downloaded_as_dated_json(as_employer):
    """The browser saves a JSON file named with today's date (D9).

    1. Anna opens /accounts/export/
    2. Expect: 200, JSON, an attachment named bauhelfer-data-<today>.json; her email in it
    """
    response = as_employer.get("data_export")

    assert response.status_code == 200
    assert response["Content-Type"] == "application/json"
    today = timezone.localdate().isoformat()
    assert response["Content-Disposition"] == (
        f'attachment; filename="bauhelfer-data-{today}.json"'
    )
    assert json.loads(response.content)["account"]["email"] == "anna@example.com"


def test_file_is_readable_in_an_editor(as_employer):
    """Indented, with letters like ß as they are, not as \\u00df escapes (D9).

    1. Anna, whose job is in the Lindwurmstraße, downloads her data
    2. Expect: "Lindwurmstraße" in the raw file; lines indented by two spaces
    """
    response = as_employer.get("data_export")

    text = response.content.decode()
    assert "Lindwurmstraße" in text
    assert '\n  "account": {' in text


def test_file_is_never_cached(as_employer):
    """No browser or proxy keeps a copy of personal data.

    1. Anna downloads her data
    2. Expect: Cache-Control with no-store and private
    """
    response = as_employer.get("data_export")

    assert "no-store" in response["Cache-Control"]
    assert "private" in response["Cache-Control"]


def test_post_is_not_allowed(as_employer):
    """The export only reads: POST gives 405.

    1. Anna sends a POST to /accounts/export/
    2. Expect: 405
    """
    response = as_employer.post("data_export")

    assert response.status_code == 405


@pytest.mark.parametrize(
    ("role", "page"),
    [("worker", "worker_profile"), ("employer", "employer_profile")],
)
def test_profile_page_links_to_the_export(role, page):
    """The worker's and the employer's own profile page offer the download (D7).

    1. A worker / an employer opens their profile page
    2. Expect: "My data" and a link "Download my data" to /accounts/export/
    """
    user = make_worker() if role == "worker" else make_employer("anna@example.com")

    response = Visitor(user).get(page)

    assertContains(response, "My data")
    assertContains(
        response,
        f'<a href="{reverse("data_export")}" class="btn btn-outline w-full sm:w-auto">'
        "Download my data</a>",
        html=True,
    )
