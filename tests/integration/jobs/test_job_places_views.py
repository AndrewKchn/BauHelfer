"""Integration tests: jobs in towns around Munich, through the Django test client (#41).

Spec: docs/specs/job-places.md (R6-R10, AC11, AC12).
"""

import pytest
from pytest_django.asserts import assertContains, assertNotContains

from apps.jobs.models import Job
from tests.support.factories import form_data, make_employer, make_job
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
    assertContains(response, ">Ottobrunn</p>", html=False)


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
    assertNotContains(response, ">Sendling</p>", html=False)
    assertContains(response, "2 open")
