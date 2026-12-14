"""Integration tests: our own 404 and 500 pages on base.html (#132, docs/specs/error-pages.md)."""

import re

import pytest
from django.urls import path, reverse
from pytest_django.asserts import assertTemplateUsed

import config.urls
from tests.support.factories import confirmed, make_worker
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(132)]

UNKNOWN = "/no-such-page/"


def broken_view(request):
    raise RuntimeError("a bug in a view")


# The site's own URLs and one that fails: the 500 test needs a view that raises, and the
# page's links ({% url 'home' %}, the logo) need the real ones. Used by @pytest.mark.urls.
urlpatterns = [path("broken/", broken_view), *config.urls.urlpatterns]


@pytest.fixture(autouse=True)
def debug_off(settings):
    """As on Render: only with DEBUG off does Django show 404.html and 500.html."""
    settings.DEBUG = False


def heading(response):
    """The page's <h1> text: the <title> repeats it, so a plain `in` would not notice a
    missing heading."""
    return re.search(r"<h1[^>]*>(.*?)</h1>", response.text, re.DOTALL).group(1).strip()


def job_list_link():
    return f'href="{reverse("home")}"'


def test_unknown_address_shows_our_404_page():
    """An unknown address answers 404 with our page and a link to the job list (AC1).

    1. As a guest, open an address that does not exist
    2. Expect: status 404, 404.html on base.html, its heading, a link to the job list
    """
    response = Visitor().client.get(UNKNOWN)

    assert response.status_code == 404
    assertTemplateUsed(response, "404.html")
    assertTemplateUsed(response, "base.html")
    assert heading(response) == "Page not found"
    assert job_list_link() in response.text


def test_404_page_keeps_the_header_for_a_logged_in_user():
    """A logged-in worker gets the 404 page with the usual header (AC2).

    1. Log in as a worker, open an address that does not exist
    2. Expect: status 404, the worker's email and the menu in the header
    """
    worker = confirmed(make_worker())

    response = Visitor(worker).client.get(UNKNOWN)

    assert response.status_code == 404
    header = response.text.split("</header>", 1)[0]
    assert worker.email in header
    assert 'aria-label="Menu"' in header


def test_404_page_is_in_the_visitors_language():
    """The 404 page speaks the language the visitor chose (AC6).

    1. Choose German with the language cookie, open an address that does not exist
    2. Expect: the German heading and link text
    """
    response = Visitor(language="de").client.get(UNKNOWN)

    assert response.status_code == 404
    assert heading(response) == "Seite nicht gefunden"
    assert "Zurück zur Jobliste" in response.text


def broken_page(visitor):
    """GET the failing view; the test client returns the 500 page instead of raising."""
    visitor.client.raise_request_exception = False
    return visitor.client.get("/broken/")


@pytest.mark.urls(__name__)
def test_error_in_a_view_shows_our_500_page():
    """A view that raises answers 500 with our page and a link to the job list (AC3).

    1. As a guest, open a page whose view raises an exception
    2. Expect: status 500, 500.html on base.html, its heading, a link to the job list
    """
    response = broken_page(Visitor())

    assert response.status_code == 500
    assertTemplateUsed(response, "500.html")
    assertTemplateUsed(response, "base.html")
    assert heading(response) == "Something went wrong"
    assert job_list_link() in response.text


@pytest.mark.urls(__name__)
def test_500_page_header_has_only_the_logo():
    """The 500 page hides the menu, the login links and the language switcher (AC4, D1).

    1. Log in as a worker, open a page whose view raises an exception
    2. Expect: the header has the logo link, but no menu, no "Log in" / "Register" and
       no language buttons
    """
    response = broken_page(Visitor(confirmed(make_worker())))

    header = response.text.split("</header>", 1)[0]
    assert f'href="{reverse("landing")}"' in header
    assert 'aria-label="Menu"' not in header
    assert "Log in" not in header
    assert "Register" not in header
    assert 'name="language"' not in header
