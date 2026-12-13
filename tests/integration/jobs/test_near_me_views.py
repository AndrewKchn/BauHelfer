"""Integration tests: "Near me" on the job list, through the Django test client (#42,
iteration 1).

Spec: docs/specs/job-map.md (R3-R9, AC6-AC8). The tap on the button (the browser's position)
is not here: the test client runs no JavaScript; it is checked by hand and by #179.
"""

import pytest
from pytest_django.asserts import assertContains, assertNotContains

from tests.support.factories import make_employer, make_job
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(42)]

# The worker's rounded point in Sendling: 0.6 km from Sendling's centre, 8.1 km from
# Bogenhausen's.
NEAR_SENDLING = {"near": "48.12,11.55", "km": "3"}


@pytest.fixture
def employer():
    """An employer with a company profile."""
    return make_employer("anna@example.com")


@pytest.fixture
def jobs(employer):
    """A demolition job in Sendling and one in Bogenhausen."""
    return {
        "sendling": make_job(employer, place="sendling"),
        "bogenhausen": make_job(employer, place="bogenhausen"),
    }


def test_near_me_lists_the_jobs_within_the_radius_with_their_distance(jobs):
    """3 km from the worker in Sendling: the Sendling job with "0.6 km", not Bogenhausen.

    1. Make a job in Sendling and one in Bogenhausen
    2. As a guest, open the job list with near 48.12,11.55 and 3 km
    3. Expect: the Sendling job with "· 0.6 km" on its card, not the Bogenhausen job;
       "1 open"
    """
    response = Visitor().get("home", data=NEAR_SENDLING)

    assertContains(response, f'href="/jobs/{jobs["sendling"].pk}/"')
    assertContains(response, "· 0.6 km")
    assertNotContains(response, f'href="/jobs/{jobs["bogenhausen"].pk}/"')
    assertContains(response, "1 open")


def test_without_near_me_the_cards_show_no_distance(jobs):
    """Without a point there is nothing to measure (D7).

    1. Make the two jobs
    2. As a guest, open the job list without filters
    3. Expect: both jobs, no " km" on any card
    """
    response = Visitor().get("home")

    assertContains(response, f'href="/jobs/{jobs["bogenhausen"].pk}/"')
    assertNotContains(response, " km</span>")


def test_distance_is_written_as_the_reader_writes_numbers(jobs):
    """A German reader sees "0,6 km", a Russian one "0,6 км".

    1. Make the two jobs
    2. Open the job list with near on, in German and then in Russian
    3. Expect: "0,6 km" in German; "0,6 км" in Russian
    """
    german = Visitor(language="de").get("home", data=NEAR_SENDLING)
    russian = Visitor(language="ru").get("home", data=NEAR_SENDLING)

    assertContains(german, "· 0,6 km")
    assertContains(russian, "· 0,6 км")


def test_radius_labels_follow_each_readers_language():
    """The radius drop-down is in the language of each request, not of the first one.

    1. Open the job list with near on in English, then in Russian
    2. Expect: "5 km" chosen in English; "5 км" chosen and "в радиусе" in Russian
    """
    english = Visitor(language="en").get("home", data={"near": "48.12,11.55"})
    russian = Visitor(language="ru").get("home", data={"near": "48.12,11.55"})

    assertContains(english, '<option value="5" selected>5 km</option>', html=True)
    assertContains(russian, '<option value="5" selected>5 км</option>', html=True)
    assertContains(russian, "в радиусе")


def test_near_me_and_the_job_type_both_apply(jobs):
    """Near me with another job type finds nothing, and "Reset filters" is offered.

    1. Make the two jobs (demolition)
    2. Open the job list with near on and job type site cleaning
    3. Expect: the hint for an empty radius (#42 D17, test_place_radius_views.py) and
       "Reset filters"
    """
    response = Visitor().get(
        "home", data={**NEAR_SENDLING, "job_type": "site_cleaning"}
    )

    assertContains(
        response, "No jobs within 3 km. Try a bigger radius or turn off Near me."
    )
    assertContains(response, "Reset filters")


def test_list_has_the_near_me_row_for_the_script():
    """The button, the radius and the error line are in the page, hidden until the script.

    1. As a guest, open the job list
    2. Expect: a hidden row with the button "Near me", the hidden field near and "within";
       the error line, hidden; the script that asks for the position; no "Turn off"
    """
    response = Visitor().get("home")

    assertContains(
        response, '<div id="near-me" class="flex flex-wrap items-center gap-2" hidden>'
    )
    assertContains(response, "Near me")
    assertContains(
        response, '<input type="hidden" name="near" id="id_near">', html=True
    )
    assertContains(response, "within")
    assertContains(
        response,
        '<p id="near-me-error" class="text-sm text-error" role="status" hidden>'
        "Location not available. Choose a location in the filter instead.</p>",
        html=True,
    )
    assertContains(response, "navigator.geolocation.getCurrentPosition")
    assertNotContains(response, "Turn off")


def test_with_near_me_on_the_button_is_pressed_and_can_be_turned_off(jobs):
    """With near on, "Near me ✓" and a link that drops only the point.

    1. Open the job list with near on and job type demolition
    2. Expect: the button is pressed ("✓", aria-pressed true); "Turn off" links to the
       list with the job type and the radius, without near
    """
    response = Visitor().get("home", data={**NEAR_SENDLING, "job_type": "demolition"})

    assertContains(response, 'aria-pressed="true"')
    assertContains(response, "Near me ✓")
    assertContains(
        response, '<a href="?km=3&amp;job_type=demolition" class="link text-sm">'
    )
