"""Integration tests: a radius around a chosen place and the filter's place search, through
the Django test client (#42, iteration 2).

Spec: docs/specs/job-map.md (R18-R26, AC21-AC24, decisions D15-D18). The taps (a suggestion,
"Near me" emptying the location) run JavaScript, so they are checked by hand and by #179.
"""

import re

import pytest
from django.urls import reverse
from pytest_django.asserts import assertContains, assertNotContains

from tests.support.factories import make_employer, make_job, make_worker
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(42)]


def suggestions(response):
    """The values and labels of the suggestion buttons, in their order."""
    return re.findall(
        r'data-place="([^"]+)" data-label="([^"]+)"', response.content.decode()
    )


@pytest.fixture
def employer():
    """An employer with a company profile."""
    return make_employer("anna@example.com")


# place_search for everyone (R23, D15, D16; AC21)


def test_place_search_answers_a_guest_and_a_worker():
    """The job list is public, so its place search is too (changes job-places.md D18).

    1. Open place_search with q=8136 as a guest, then as a worker
    2. Expect: 200 for both, with Sendling and Sendling-Westpark suggested
    """
    guest = Visitor().get("place_search", data={"q": "8136"})
    worker = Visitor(make_worker()).get("place_search", data={"q": "8136"})

    for response in (guest, worker):
        assert response.status_code == 200
        assert [value for value, _ in suggestions(response)][:2] == [
            "sendling",
            "sendling_westpark",
        ]


def test_filter_suggestions_end_with_outside_the_city():
    """In the filter the last suggestion means every job outside the city (D16).

    1. As a guest, open place_search with q=8136 and for=filter, then without for
    2. Expect: the last button "Outside the city" with for=filter; "Another place outside
       the city" without it (the job form, unchanged)
    """
    in_filter = Visitor().get("place_search", data={"q": "8136", "for": "filter"})
    in_form = Visitor().get("place_search", data={"q": "8136"})

    assert suggestions(in_filter)[-1] == ("outside_munich", "Outside the city")
    assert suggestions(in_form)[-1] == (
        "outside_munich",
        "Another place outside the city",
    )


# A radius around a place on the list (R20, R22; AC22)


def test_a_radius_around_a_place_lists_its_neighbours_with_their_distance(employer):
    """Sendling and 3 km: the Sendling-Westpark job is listed with "· 2.0 km".

    1. Make jobs in Sendling-Westpark and Bogenhausen
    2. As a guest, open the job list with place Sendling and 3 km
    3. Expect: the Sendling-Westpark job with "· 2.0 km", not the Bogenhausen job
    """
    westpark = make_job(employer, place="sendling_westpark")
    bogenhausen = make_job(employer, place="bogenhausen")

    response = Visitor().get("home", data={"place": "sendling", "km": "3"})

    assertContains(response, f'href="/jobs/{westpark.pk}/"')
    assertContains(response, "· 2.0 km")
    assertNotContains(response, f'href="/jobs/{bogenhausen.pk}/"')


def test_a_town_is_a_filter_of_its_own(employer):
    """?place=ottobrunn lists only the Ottobrunn job (changes job-places.md R9).

    1. Make jobs in Ottobrunn and Sendling
    2. As a guest, open the job list with place Ottobrunn
    3. Expect: the Ottobrunn job, not the Sendling job
    """
    ottobrunn = make_job(employer, place="ottobrunn")
    sendling = make_job(employer, place="sendling")

    response = Visitor().get("home", data={"place": "ottobrunn"})

    assertContains(response, f'href="/jobs/{ottobrunn.pk}/"')
    assertNotContains(response, f'href="/jobs/{sendling.pk}/"')


# The hint for an empty list (R26, D17; AC23)


def test_an_empty_radius_says_that_everything_is_farther(employer):
    """Nothing within 3 km of Sendling: the hint names the radius.

    1. Make a job in Bogenhausen
    2. Open the job list with place Sendling and 3 km
    3. Expect: "No jobs within 3 km. Try a bigger radius."
    """
    make_job(employer, place="bogenhausen")

    response = Visitor().get("home", data={"place": "sendling", "km": "3"})

    assertContains(response, "No jobs within 3 km. Try a bigger radius.")
    assertNotContains(response, "No jobs match these filters.")


def test_an_empty_near_me_also_offers_to_turn_it_off(employer):
    """Nothing within 5 km of the worker: the hint also names "Near me".

    1. Make a job in Bogenhausen
    2. Open the job list with near 53.55,10.00 (Hamburg), no km
    3. Expect: "No jobs within 5 km. Try a bigger radius or turn off Near me."
    """
    make_job(employer, place="bogenhausen")

    response = Visitor().get("home", data={"near": "53.55,10.00"})

    assertContains(
        response, "No jobs within 5 km. Try a bigger radius or turn off Near me."
    )


def test_without_a_radius_the_old_message_stays(employer):
    """A job type that finds nothing keeps "No jobs match these filters.".

    1. Make a demolition job
    2. Open the job list with job type site cleaning
    3. Expect: "No jobs match these filters.", no "within"
    """
    make_job(employer)

    response = Visitor().get("home", data={"job_type": "site_cleaning"})

    assertContains(response, "No jobs match these filters.")
    assertNotContains(response, "No jobs within")


def test_the_hint_is_translated():
    """A Russian reader gets the hint in Russian.

    1. Open the job list in Russian with place Sendling and 3 km, no jobs
    2. Expect: "В радиусе 3 км вакансий нет."
    """
    response = Visitor(language="ru").get("home", data={"place": "sendling", "km": "3"})

    assertContains(response, "В радиусе 3 км вакансий нет.")


# The filter's search field and the shared script (R24, R25, D18; AC24)


def test_list_has_the_search_field_the_plain_list_and_within():
    """The filter asks place_search for the filter, keeps the plain list, shows "within".

    1. As a guest, open the job list
    2. Expect: a search field with hx-get to place_search and for=filter; the plain
       <select name="place">; "within" outside the hidden "Near me" row; the shared
       script
    """
    response = Visitor().get("home")
    html = response.content.decode()
    near_me_row = html[html.index('<div id="near-me"') : html.index("near-me-error")]

    assertContains(response, f'hx-get="{reverse("place_search")}"')
    assertContains(response, """hx-vals='{"for": "filter"}'""")
    assertContains(response, '<select name="place"')
    assert 'name="km"' in html
    assert 'name="km"' not in near_me_row
    assertContains(response, "/static/js/place_search.js")


def test_search_field_shows_the_chosen_place():
    """After "Show" the search field holds the chosen place's name.

    1. Open the job list with place Ottobrunn
    2. Expect: the search field's value is "Ottobrunn"
    """
    response = Visitor().get("home", data={"place": "ottobrunn"})

    assertContains(response, 'value="Ottobrunn"')


def test_search_field_shows_outside_the_city():
    """ "Outside the city" is shown by its filter label, not left empty (D16).

    1. Open the job list with place "outside the city"
    2. Expect: the search field's value is "Outside the city"
    """
    response = Visitor().get("home", data={"place": "outside_munich"})

    assertContains(response, 'value="Outside the city"')


def test_job_form_uses_the_shared_script(employer):
    """The job form loads the same script and has no inline copy of it (D18).

    1. As an employer, open the job form
    2. Expect: /static/js/place_search.js; no inline "const choose"; no for=filter
    """
    response = Visitor(employer).get("job_create")

    assertContains(response, "/static/js/place_search.js")
    assertNotContains(response, "const choose")
    assertNotContains(response, "hx-vals")
