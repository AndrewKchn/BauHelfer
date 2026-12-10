"""Unit tests: the centres of the job places and Job.map_point (#41, iteration 1).

Spec: docs/specs/job-places.md (R1-R4, AC1-AC5, decisions D1, D5-D8).
"""

import pytest

from apps.jobs.models import District, Job
from apps.jobs.places import CENTRES
from tests.support.factories import make_employer, make_job

pytestmark = [pytest.mark.story(41)]

# Munich's bounding box, a little wider than the city limits (AC2).
MUNICH_LATITUDE = (48.06, 48.25)
MUNICH_LONGITUDE = (11.36, 11.73)


# The centres (R1, R2, AC1-AC3)


def test_every_city_district_has_a_centre():
    """Each of the 25 Munich districts has a centre, and nothing else has one.

    1. Read the keys of CENTRES
    2. Expect: exactly the districts of District without "outside the city"
    """
    city = set(District) - {District.OUTSIDE_MUNICH}

    assert set(CENTRES) == city


def test_outside_the_city_has_no_centre():
    """The entry "outside the city" is a whole region, so it has no centre (D5).

    1. Look up "outside the city" in CENTRES
    2. Expect: not there
    """
    assert District.OUTSIDE_MUNICH not in CENTRES


def test_centres_lie_inside_munich():
    """Every centre lies inside Munich's bounding box.

    1. Read every centre in CENTRES
    2. Expect: latitude 48.06-48.25 and longitude 11.36-11.73, none swapped
    """
    for district, (latitude, longitude) in CENTRES.items():
        assert MUNICH_LATITUDE[0] < latitude < MUNICH_LATITUDE[1], district
        assert MUNICH_LONGITUDE[0] < longitude < MUNICH_LONGITUDE[1], district


def test_no_two_districts_share_a_centre():
    """Each district has its own centre: no copied line.

    1. Collect the centres of all districts
    2. Expect: 25 different points
    """
    assert len(set(CENTRES.values())) == len(CENTRES)


# Job.map_point (R3, AC4)


def test_map_point_is_the_district_centre():
    """A job in Sendling stands at Sendling's centre.

    1. Make an unsaved job in Sendling
    2. Expect: map_point is 48.115 / 11.547, Sendling's centroid in OpenStreetMap
    """
    job = Job(district=District.SENDLING)

    assert job.map_point == (48.115, 11.547)


def test_map_point_outside_the_city_is_none():
    """A job outside the city has no point on the map (D5).

    1. Make an unsaved job "outside the city"
    2. Expect: map_point is None
    """
    job = Job(district=District.OUTSIDE_MUNICH)

    assert job.map_point is None


@pytest.mark.django_db
def test_map_point_asks_no_query(django_assert_num_queries):
    """The point comes from the district alone: no database query (R3).

    1. Save a job in Laim and load it again
    2. Read map_point
    3. Expect: no query, Laim's centre
    """
    job = Job.objects.get(
        pk=make_job(make_employer("e@example.com"), district="laim").pk
    )

    with django_assert_num_queries(0):
        point = job.map_point

    assert point == CENTRES[District.LAIM]


# Fields (R4, AC5)


def test_job_has_no_coordinate_fields():
    """The always-empty latitude / longitude fields are gone (D7).

    1. Read the names of Job's fields
    2. Expect: neither latitude nor longitude
    """
    names = {field.name for field in Job._meta.get_fields()}

    assert "latitude" not in names
    assert "longitude" not in names
