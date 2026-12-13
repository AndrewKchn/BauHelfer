"""Unit tests: a radius around a chosen place in the job filters (#42, iteration 2).

Spec: docs/specs/job-map.md (R18-R22, AC16-AC20, decisions D11-D14).
The filter lists every place (D11); "within" makes the chosen place the centre of a radius
(D12); "Near me" wins over a place (D13); "Outside the city" has no centre (D14).
"""

import pytest

from apps.jobs.forms import JobFilterForm, JobForm
from apps.jobs.models import Job, Place
from tests.support.factories import make_employer, make_job

pytestmark = [pytest.mark.story(42)]

# The worker's rounded point in Sendling: 0.6 km from Sendling's centre, 8.1 km from
# Bogenhausen's.
NEAR_SENDLING = "48.12,11.55"


@pytest.fixture
def jobs():
    """One job in Sendling, Sendling-Westpark (2.0 km from Sendling), Bogenhausen (about
    7.5 km), Ottobrunn and "outside the city" each."""
    employer = make_employer("anna@example.com")
    return {
        place: make_job(employer, place=place)
        for place in [
            "sendling",
            "sendling_westpark",
            "bogenhausen",
            "ottobrunn",
            "outside_munich",
        ]
    }


def kept_places(data):
    """The places of the upcoming jobs that JobFilterForm(data) keeps, as a set."""
    kept = JobFilterForm(data).filter(Job.objects.upcoming())
    return {job.place for job in kept}


# The filter's location list (R18, AC16)


def test_filter_lists_every_place_in_the_job_forms_groups():
    """The filter offers the districts and the towns in groups, as the job form does (D11).

    1. Read the choices of the filter's and the job form's place fields
    2. Expect: "All locations"; "Munich" and "Around Munich" with the same places as the
       job form; "Outside the city" last; label "Location"
    """
    field = JobFilterForm().fields["place"]
    all_locations, (munich, districts), (around, towns), outside = field.choices
    _, form_districts, form_towns, _ = JobForm().fields["place"].choices

    assert (all_locations[0], str(all_locations[1])) == ("", "All locations")
    assert str(munich) == "Munich"
    assert districts == form_districts[1]
    assert str(around) == "Around Munich"
    assert towns == form_towns[1]
    assert (outside[0], str(outside[1])) == ("outside_munich", "Outside the city")
    assert str(field.label) == "Location"


# A town and "Outside the city" (R18, D14, AC18)


@pytest.mark.django_db
def test_a_town_filters_to_that_town(jobs):
    """?place=ottobrunn keeps only Ottobrunn (changes job-places.md R9).

    1. Make the five jobs
    2. Filter by Ottobrunn
    3. Expect: only the Ottobrunn job
    """
    assert kept_places({"place": "ottobrunn"}) == {"ottobrunn"}


@pytest.mark.django_db
def test_no_radius_around_outside_the_city(jobs):
    """ "Outside the city" with 5 km works as without a radius: it has no centre (D14).

    1. Make the five jobs
    2. Filter by "Outside the city" and 5 km
    3. Expect: the jobs in Ottobrunn and outside the city
    """
    assert kept_places({"place": "outside_munich", "km": "5"}) == {
        "ottobrunn",
        "outside_munich",
    }


@pytest.mark.django_db
def test_a_radius_without_a_place_filters_nothing(jobs):
    """5 km with "All locations" and no "Near me" has no centre, so it filters nothing.

    1. Make the five jobs
    2. Filter by 5 km only
    3. Expect: all five jobs
    """
    assert kept_places({"km": "5"}) == set(jobs)


# A radius around a place (R19, R20, AC17)


@pytest.mark.django_db
def test_a_radius_around_a_place_keeps_its_neighbours(jobs):
    """Sendling and 3 km: Sendling and Sendling-Westpark, not Bogenhausen or outside.

    1. Make the five jobs
    2. Filter by Sendling and 3 km
    3. Expect: the jobs in Sendling and Sendling-Westpark
    """
    assert kept_places({"place": "sendling", "km": "3"}) == {
        "sendling",
        "sendling_westpark",
    }


@pytest.mark.django_db
def test_a_place_without_a_radius_keeps_only_that_place(jobs):
    """ "Only this place" (no km) filters as before: Sendling only.

    1. Make the five jobs
    2. Filter by Sendling, no km
    3. Expect: only the Sendling job
    """
    assert kept_places({"place": "sendling"}) == {"sendling"}


@pytest.mark.django_db
def test_an_invalid_radius_around_a_place_is_only_this_place(jobs):
    """km=7 without "Near me" counts as "Only this place", not as 5 km (R19).

    1. Make the five jobs
    2. Filter by Sendling and km 7
    3. Expect: only the Sendling job
    """
    assert kept_places({"place": "sendling", "km": "7"}) == {"sendling"}


# "Near me" wins (R21, D13, AC19)


@pytest.mark.django_db
def test_near_me_wins_over_a_place(jobs):
    """With "Near me" and Bogenhausen chosen, the radius is around the worker.

    1. Make the five jobs
    2. Filter with near 48.12,11.55, 3 km and the place Bogenhausen
    3. Expect: Sendling and Sendling-Westpark (near the worker), not Bogenhausen
    """
    assert kept_places({"near": NEAR_SENDLING, "km": "3", "place": "bogenhausen"}) == {
        "sendling",
        "sendling_westpark",
    }


@pytest.mark.django_db
def test_an_invalid_point_leaves_the_place_alone(jobs):
    """near=moon is ignored, so Sendling with no km is still "Only this place".

    1. Make the five jobs
    2. Filter with near "moon" and the place Sendling
    3. Expect: only the Sendling job
    """
    assert kept_places({"near": "moon", "place": "sendling"}) == {"sendling"}


# The distance from the centre of the radius (R22, AC20)


def test_distance_is_measured_from_the_chosen_place():
    """With Sendling and 3 km, Sendling-Westpark is about 2.0 km away; Sendling itself has
    no distance ("Sendling · 0.0 km" says nothing, R22).

    1. Make the form with Sendling and 3 km
    2. Expect: Sendling-Westpark about 2.0 km, Sendling None
    """
    form = JobFilterForm({"place": "sendling", "km": "3"})

    assert form.distance_of(Place.SENDLING_WESTPARK) == pytest.approx(2.0, abs=0.05)
    assert form.distance_of(Place.SENDLING) is None


def test_no_distance_without_a_radius():
    """Sendling with "Only this place" has no radius, so no distance (D7, R22).

    1. Make the form with Sendling and no km
    2. Expect: Sendling-Westpark's distance is None
    """
    assert (
        JobFilterForm({"place": "sendling"}).distance_of(Place.SENDLING_WESTPARK)
        is None
    )


def test_no_distance_from_outside_the_city():
    """ "Outside the city" with 5 km has no centre, so no distance (D14).

    1. Make the form with "Outside the city" and 5 km
    2. Expect: Sendling's distance is None
    """
    form = JobFilterForm({"place": "outside_munich", "km": "5"})

    assert form.distance_of(Place.SENDLING) is None


def test_with_near_me_the_chosen_place_keeps_its_distance():
    """ "Near me" wins, so a place left in the address is measured like any other (D13).

    1. Make the form with near 48.12,11.55 and the place Sendling
    2. Expect: Sendling about 0.6 km from the worker
    """
    form = JobFilterForm({"near": NEAR_SENDLING, "place": "sendling"})

    assert form.distance_of(Place.SENDLING) == pytest.approx(0.6, abs=0.05)
