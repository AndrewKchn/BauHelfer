"""Unit tests: the jobs of the map grouped by place (#42, iteration 3; #191, iteration 4).

Spec: docs/specs/job-map.md (R12, AC9, decision D3; R23, AC16). All jobs of a place stand on
its centre (job-places.md D1), so the map shows one marker per place with the number of its
jobs. The list and the map page build the map's context with one function (#191).
"""

import pytest

from apps.jobs.forms import JobFilterForm
from apps.jobs.models import Job, Place
from apps.jobs.places import CENTRES, group_by_place
from apps.jobs.views import map_context
from tests.support.factories import make_employer, make_job

pytestmark = [pytest.mark.django_db, pytest.mark.story(42)]


@pytest.fixture
def employer():
    """An employer with a company profile."""
    return make_employer("anna@example.com")


def test_jobs_are_grouped_by_place_with_its_centre(employer):
    """Three jobs in Sendling, one in Moosach, one outside: two groups, one job left over.

    1. Make three jobs in Sendling, one in Moosach and one "outside the city"
    2. Group them by place
    3. Expect: Sendling with its 3 jobs at its centre, Moosach with 1 at its centre; the
       job outside the city in no group
    """
    sendling = [make_job(employer, place="sendling") for _ in range(3)]
    moosach = make_job(employer, place="moosach")
    outside = make_job(employer, place="outside_munich")

    groups, without_point = group_by_place(Job.objects.order_by("pk"))

    assert [(group.place, group.point, group.jobs) for group in groups] == [
        (Place.SENDLING, CENTRES[Place.SENDLING], sendling),
        (Place.MOOSACH, CENTRES[Place.MOOSACH], [moosach]),
    ]
    assert without_point == [outside]


def test_groups_keep_the_order_of_the_jobs(employer):
    """A group's jobs keep the list's order; the groups follow their first job.

    1. Make jobs in Moosach, Sendling, Moosach, in this order
    2. Group them by place
    3. Expect: Moosach first with its two jobs in order, then Sendling
    """
    first = make_job(employer, place="moosach")
    second = make_job(employer, place="sendling")
    third = make_job(employer, place="moosach")

    groups, without_point = group_by_place(Job.objects.order_by("pk"))

    assert [group.place for group in groups] == [Place.MOOSACH, Place.SENDLING]
    assert groups[0].jobs == [first, third]
    assert groups[1].jobs == [second]
    assert without_point == []


def test_no_jobs_no_groups():
    """An empty list gives no groups and nothing left over.

    1. Group no jobs
    2. Expect: no groups, no jobs without a point
    """
    assert group_by_place(Job.objects.none()) == ([], [])


@pytest.mark.story(191)
def test_map_context_holds_the_places_and_the_workers_point(employer):
    """The map's context: one point per place with its count, and "You" with "Near me".

    1. Make two jobs in Sendling and one in Moosach; read the filters with "Near me" on
    2. Build the map's context for these jobs (the list and the map page share it)
    3. Expect: Sendling with 2 jobs and Moosach with 1, each at its centre; the worker's
       point as "you"
    """
    make_job(employer, place="sendling")
    make_job(employer, place="sendling")
    make_job(employer, place="moosach")
    filter_form = JobFilterForm({"near": "48.12,11.55"})
    filter_form.is_valid()

    context = map_context(filter_form, list(Job.objects.order_by("pk")))

    assert [
        (place["id"], place["at"], place["count"])
        for place in context["map_data"]["places"]
    ] == [
        (Place.SENDLING, CENTRES[Place.SENDLING], 2),
        (Place.MOOSACH, CENTRES[Place.MOOSACH], 1),
    ]
    assert context["map_data"]["you"] == (48.12, 11.55)
