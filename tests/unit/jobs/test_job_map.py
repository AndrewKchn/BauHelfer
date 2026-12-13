"""Unit tests: the jobs of the map grouped by place (#42, iteration 3).

Spec: docs/specs/job-map.md (R12, AC9, decision D3). All jobs of a place stand on its centre
(job-places.md D1), so the map shows one marker per place with the number of its jobs.
"""

import pytest

from apps.jobs.models import Job, Place
from apps.jobs.places import CENTRES, group_by_place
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
