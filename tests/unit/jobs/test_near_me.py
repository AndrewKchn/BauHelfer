"""Unit tests: "Near me", the distance to a job's place and the filter by it (#42, iteration 1).

Spec: docs/specs/job-map.md (R1-R6, AC1-AC5, decisions D1, D4-D8).
The worker's point comes rounded to 2 decimals (D1); a job's point is the centre of its place
(job-places.md D1), so every distance is to that centre (D5).
"""

import pytest

from apps.jobs.forms import JobFilterForm
from apps.jobs.models import Job, Place
from apps.jobs.places import CENTRES, DISTRICT_CENTRES, distance_km, places_within
from tests.support.factories import make_employer, make_job

pytestmark = [pytest.mark.story(42)]

MARIENPLATZ = (48.137, 11.575)
MUNICH_AIRPORT = (48.354, 11.786)
# The worker's rounded point in Sendling, as the browser sends it: 0.6 km from Sendling's
# centre, 3.4 km from Altstadt-Lehel's, 8.1 km from Bogenhausen's.
NEAR_SENDLING = "48.12,11.55"


@pytest.fixture
def employer():
    """An employer with a company profile."""
    return make_employer("anna@example.com")


@pytest.fixture
def jobs(employer):
    """One job in Sendling, Altstadt-Lehel, Bogenhausen and "outside the city" each."""
    return {
        place: make_job(employer, place=place)
        for place in ["sendling", "altstadt_lehel", "bogenhausen", "outside_munich"]
    }


def kept_places(data):
    """The places of the upcoming jobs that JobFilterForm(data) keeps, as a set."""
    kept = JobFilterForm(data).filter(Job.objects.upcoming())
    return {job.place for job in kept}


# The distance (R1, AC1)


def test_distance_from_marienplatz_to_the_airport():
    """The straight distance from Marienplatz to Munich Airport is about 29 km.

    1. Measure from Marienplatz to the airport
    2. Expect: 29 km, give or take 0.5 km
    """
    assert distance_km(MARIENPLATZ, MUNICH_AIRPORT) == pytest.approx(29, abs=0.5)


def test_distance_to_itself_is_zero():
    """A point is 0 km from itself.

    1. Measure from Marienplatz to Marienplatz
    2. Expect: 0
    """
    assert distance_km(MARIENPLATZ, MARIENPLATZ) == 0


def test_distance_is_the_same_both_ways():
    """There and back is the same distance.

    1. Measure Marienplatz -> airport and airport -> Marienplatz
    2. Expect: the same number
    """
    there = distance_km(MARIENPLATZ, MUNICH_AIRPORT)
    back = distance_km(MUNICH_AIRPORT, MARIENPLATZ)

    assert there == pytest.approx(back)


# The places within a radius (R2, AC2)


def test_places_within_3_km_of_sendling():
    """From Sendling's centre, 3 km reach Sendling and Sendling-Westpark, not Freising.

    1. Ask for the places within 3 km of Sendling's centre
    2. Expect: Sendling at 0 km, Sendling-Westpark at about 2 km; no Freising
    """
    near = places_within(CENTRES[Place.SENDLING], 3)

    assert near[Place.SENDLING] == 0
    assert near[Place.SENDLING_WESTPARK] == pytest.approx(2.0, abs=0.1)
    assert Place.FREISING not in near


def test_a_place_at_exactly_the_radius_is_within():
    """ "At most 5 km" includes 5 km itself (R2).

    1. Ask for the places within 0 km of Sendling's centre
    2. Expect: only Sendling, at 0 km
    """
    assert places_within(CENTRES[Place.SENDLING], 0) == {Place.SENDLING: 0}


def test_outside_the_city_is_never_within_reach():
    """ "Outside the city" has no centre, so no radius reaches it (D6).

    1. Ask for the places within 1000 km of Marienplatz
    2. Expect: every place with a centre, and not "outside the city"
    """
    near = places_within(MARIENPLATZ, 1000)

    assert set(near) == set(CENTRES)
    assert Place.OUTSIDE_MUNICH not in near


def test_all_districts_lie_within_20_km_of_marienplatz():
    """The biggest radius covers the whole city (D4).

    1. Ask for the places within 20 km of Marienplatz
    2. Expect: all 25 districts are in it
    """
    near = places_within(MARIENPLATZ, 20)

    assert set(DISTRICT_CENTRES) <= set(near)


# The form's fields (R3)


def test_km_offers_only_this_place_and_3_5_10_20():
    """ "within" offers "Only this place", 3, 5, 10 and 20 km (D4; changed by D12).

    1. Read the choices of the field km
    2. Expect: "" ("Only this place"), then "3", "5", "10", "20", labelled "3 km" ...
    """
    form = JobFilterForm({})

    assert form.fields["km"].choices == [
        ("", "Only this place"),
        ("3", "3 km"),
        ("5", "5 km"),
        ("10", "10 km"),
        ("20", "20 km"),
    ]


def test_radius_is_5_km_only_with_near_me():
    """Without "Near me" no radius is chosen; with it the drop-down shows 5 km (R5, R19).

    1. Make the form from an empty query string, then with only a valid near
    2. Expect: km "" without near; km "5" with near
    """
    assert JobFilterForm({})["km"].value() == ""
    assert JobFilterForm({"near": NEAR_SENDLING})["km"].value() == "5"


def test_near_is_a_hidden_field():
    """The worker's point is filled by the button, not typed (R3, R7).

    1. Render the field near
    2. Expect: a hidden input
    """
    form = JobFilterForm()

    assert 'type="hidden"' in str(form["near"])


# The filter (R4, AC3)


@pytest.mark.django_db
def test_near_keeps_the_jobs_within_the_radius(jobs):
    """3 km from the worker in Sendling: the Sendling job stays, the others go.

    1. Make jobs in Sendling, Altstadt-Lehel, Bogenhausen and "outside the city"
    2. Filter with near 48.12,11.55 and 3 km
    3. Expect: only the Sendling job
    """
    assert kept_places({"near": NEAR_SENDLING, "km": "3"}) == {"sendling"}


@pytest.mark.django_db
def test_a_bigger_radius_keeps_more_jobs_but_not_outside(jobs):
    """20 km reach Bogenhausen, but never a job "outside the city" (D6).

    1. Make the four jobs
    2. Filter with near 48.12,11.55 and 20 km
    3. Expect: Sendling, Altstadt-Lehel and Bogenhausen; not "outside the city"
    """
    assert kept_places({"near": NEAR_SENDLING, "km": "20"}) == {
        "sendling",
        "altstadt_lehel",
        "bogenhausen",
    }


@pytest.mark.django_db
def test_near_combines_with_the_other_filters(jobs, employer):
    """Near me and the job type both apply ("and").

    1. Make the four jobs (demolition) and a site cleaning job in Sendling
    2. Filter with near 48.12,11.55, 3 km and job type site cleaning
    3. Expect: only the site cleaning job in Sendling
    """
    cleaning = make_job(employer, place="sendling", job_type="site_cleaning")

    kept = JobFilterForm(
        {"near": NEAR_SENDLING, "km": "3", "job_type": "site_cleaning"}
    ).filter(Job.objects.upcoming())

    assert list(kept) == [cleaning]


# Values that are not valid (R5, AC4)


@pytest.mark.django_db
@pytest.mark.parametrize(
    "near", ["moon", "48.1", "48.123,11.5", "91,0", "48.1,181", "48.1,11.5,3"]
)
def test_an_invalid_point_filters_nothing(jobs, near):
    """A point that is not two numbers with at most 2 decimals is ignored.

    1. Make the four jobs
    2. Filter with the invalid near and 3 km
    3. Expect: all four jobs
    """
    assert kept_places({"near": near, "km": "3"}) == set(jobs)


@pytest.mark.django_db
def test_negative_numbers_are_a_valid_point(jobs):
    """A point west of Greenwich or south of the equator is still a point.

    1. Make the four jobs
    2. Filter with near -33.87,151.21 (Sydney) and 20 km
    3. Expect: no job, none is near Sydney
    """
    assert kept_places({"near": "-33.87,151.21", "km": "20"}) == set()


@pytest.mark.django_db
def test_an_invalid_radius_counts_as_5_km(jobs):
    """km=7 is not in the list, so the radius is 5 km.

    1. Make the four jobs
    2. Filter with near 48.12,11.55 and km 7
    3. Expect: Sendling (0.6 km) and Altstadt-Lehel (3.4 km), not Bogenhausen (8.1 km)
    """
    assert kept_places({"near": NEAR_SENDLING, "km": "7"}) == {
        "sendling",
        "altstadt_lehel",
    }


@pytest.mark.django_db
def test_an_empty_radius_counts_as_5_km(jobs):
    """Near me without a radius uses 5 km (D4).

    1. Make the four jobs
    2. Filter with near 48.12,11.55 and no km
    3. Expect: Sendling and Altstadt-Lehel, not Bogenhausen
    """
    assert kept_places({"near": NEAR_SENDLING}) == {"sendling", "altstadt_lehel"}


@pytest.mark.django_db
def test_a_radius_without_a_point_filters_nothing(jobs):
    """km alone does nothing.

    1. Make the four jobs
    2. Filter with km 3 and no near
    3. Expect: all four jobs
    """
    assert kept_places({"km": "3"}) == set(jobs)


# has_filters and the distance on the card (R5, R6, AC5)


def test_near_alone_counts_as_a_filter():
    """With near on, "Reset filters" is shown.

    1. Make the form with near 48.12,11.55 only
    2. Expect: has_filters is True
    """
    assert JobFilterForm({"near": NEAR_SENDLING}).has_filters is True


def test_an_invalid_point_is_not_a_filter():
    """near=moon is ignored, so it is no filter either.

    1. Make the form with near "moon" only
    2. Expect: has_filters is False
    """
    assert JobFilterForm({"near": "moon"}).has_filters is False


def test_distance_of_a_place_with_near_on():
    """The form gives the distance from the worker to a place's centre.

    1. Make the form with near 48.12,11.55
    2. Expect: Sendling about 0.6 km, Bogenhausen about 8.1 km; "outside the city" None
    """
    form = JobFilterForm({"near": NEAR_SENDLING})

    assert form.distance_of(Place.SENDLING) == pytest.approx(0.6, abs=0.05)
    assert form.distance_of(Place.BOGENHAUSEN) == pytest.approx(8.1, abs=0.05)
    assert form.distance_of(Place.OUTSIDE_MUNICH) is None


def test_distance_of_a_place_without_near():
    """Without near there is no distance to show (D7).

    1. Make the form without near
    2. Expect: Sendling's distance is None
    """
    assert JobFilterForm({}).distance_of(Place.SENDLING) is None
