"""Integration tests: jobs in towns around Munich and the place search, through the
Django test client (#41).

Spec: docs/specs/job-places.md (R6-R10, R14-R17, AC11, AC12, AC17, AC18).
"""

import re

import pytest
from django.urls import reverse
from pytest_django.asserts import assertContains, assertNotContains

from apps.jobs.models import Job
from tests.support.factories import form_data, make_employer, make_job, make_worker
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(41)]


@pytest.fixture
def employer():
    """An employer with a company profile; English, so the tests read English texts."""
    return make_employer("anna@example.com")


def test_job_posted_in_a_town_is_listed_with_its_name(employer):
    """A job posted in Ottobrunn is saved there and its card says "Ottobrunn".

    1. Log in as an employer, send the job form with the location Ottobrunn
    2. Expect: the job is saved with place "ottobrunn"
    3. Open the job list as a guest
    4. Expect: the card shows "Ottobrunn"
    """
    Visitor(employer).post("job_create", data=form_data(place="ottobrunn"))

    job = Job.objects.get()
    assert job.place == "ottobrunn"
    response = Visitor().get("home")
    assertContains(response, ">Ottobrunn</span>", html=False)


def test_outside_filter_shows_towns_and_outside_not_districts(employer):
    """?place=outside_munich lists the jobs in towns and outside the city, not in Sendling.

    1. Save jobs in Sendling, Ottobrunn and "outside the city"
    2. Open the job list with ?place=outside_munich
    3. Expect: "Outside the city" is chosen; the Ottobrunn and the outside job are listed,
       the Sendling job is not; "2 open"
    """
    make_job(employer, place="sendling")
    make_job(employer, place="ottobrunn")
    make_job(employer, place="outside_munich")

    response = Visitor().get("home", data={"place": "outside_munich"})

    assert {job.place for job in response.context["jobs"]} == {
        "ottobrunn",
        "outside_munich",
    }
    assertContains(
        response, '<option value="outside_munich" selected>Outside the city</option>'
    )
    assertContains(response, "Ottobrunn")
    assertContains(response, "Munich area (outside the city)")
    assertNotContains(response, ">Sendling</span>", html=False)
    assertContains(response, "2 open")


# The place search (R14-R17, AC17, AC18)


def suggestions(response):
    """The values of the suggestion buttons, in their order."""
    return re.findall(r'data-place="([^"]+)"', response.content.decode())


def test_search_by_postcode_suggests_its_places_then_outside(employer):
    """?q=8136 suggests Sendling and Sendling-Westpark, then "Another place outside the city".

    1. As an employer, open place_search with q=8136
    2. Expect: 200; the buttons Sendling, Sendling-Westpark, outside_munich in this order;
       their postcodes next to the names; no "Nothing found"
    """
    response = Visitor(employer).get("place_search", data={"q": "8136"})

    assert response.status_code == 200
    assert suggestions(response) == ["sendling", "sendling_westpark", "outside_munich"]
    assertContains(response, "81369 81371 81373")
    assertContains(response, "Another place outside the city")
    assertNotContains(response, "Nothing found")


def test_search_without_result_says_so_and_offers_outside(employer):
    """?q=xyz says "Nothing found" and still offers "Another place outside the city".

    1. As an employer, open place_search with q=xyz
    2. Expect: "Nothing found"; one button, outside_munich
    """
    response = Visitor(employer).get("place_search", data={"q": "xyz"})

    assertContains(response, "Nothing found")
    assert suggestions(response) == ["outside_munich"]


def test_search_is_for_employers_only():
    """A guest is sent to log in, a worker is refused (D18).

    1. Open place_search as a guest, then as a worker
    2. Expect: a redirect to the login page; 403
    """
    guest = Visitor().get("place_search", data={"q": "8136"})
    worker = Visitor(make_worker()).get("place_search", data={"q": "8136"})

    assert guest.status_code == 302
    assert guest["Location"].startswith(reverse("login"))
    assert worker.status_code == 403


def test_job_form_has_the_search_field_and_the_plain_list(employer):
    """The job form asks place_search through HTMX and keeps the plain list for no-JS.

    1. As an employer, open the job form
    2. Expect: a search field with hx-get to place_search, whose newest request replaces the
       one in flight; the plain <select name="place">
    """
    response = Visitor(employer).get("job_create")

    assertContains(response, f'hx-get="{reverse("place_search")}"')
    assertContains(response, 'placeholder="Postcode or place"')
    # The latest typing wins over the focus request (found on the built screenshot).
    assertContains(response, 'hx-sync="this:replace"')
    assertContains(response, '<select name="place"')


def test_edit_form_search_field_shows_the_jobs_place(employer):
    """On the edit page the search field shows the job's place (R17).

    1. Save a job in Ottobrunn, open its edit page
    2. Expect: the search field holds "Ottobrunn"
    """
    job = make_job(employer, place="ottobrunn")

    response = Visitor(employer).get("job_edit", job.pk)

    assertContains(response, 'value="Ottobrunn"')
