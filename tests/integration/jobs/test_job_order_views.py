"""Integration tests: jobs at the same date and time keep one order on every page (#179).

Found in the M7 coverage review: the job list, its map, "My jobs" and "My applications"
sorted only by date and start time, so PostgreSQL could return two jobs at the same time in
any order: a job could even stand on two pages of the list and another on none. Each test
here makes PostgreSQL's own order differ from the order of creation: saving a row again
writes a new copy of it after the others, so without a last sort key it comes last. The
earlier created job must come first.

The job list and "My jobs" get the same last key but no test here: their queries group the
rows by id (the counts of applications and workers found), and PostgreSQL then happened to
return them in that order, so such a test passed with the bug too.
"""

import pytest

from apps.jobs.models import Application
from tests.support.factories import make_employer, make_job, make_worker
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(179)]


@pytest.fixture
def employer():
    """Anna, an employer."""
    return make_employer("anna@example.com")


def two_jobs_at_the_same_time(employer, **fields_of_the_first):
    """Two jobs at the same date and time; the first saved again after the second."""
    first = make_job(employer, **fields_of_the_first)
    second = make_job(employer, place="moosach")
    first.description = "Tear down a garden shed, then sweep."
    first.save()
    return first, second


def test_job_map_keeps_the_order_of_creation(employer):
    """The map page lists the places of two jobs at the same time in the order posted.

    1. A job in Sendling, then one in Moosach, same date and time; Sendling edited later
    2. Open the map page as a guest
    3. Expect: the Sendling group first
    """
    two_jobs_at_the_same_time(employer, place="sendling")

    response = Visitor().get("job_map")

    assert [group.place.value for group in response.context["groups"]] == [
        "sendling",
        "moosach",
    ]


def test_my_applications_keeps_the_order_of_creation(employer):
    """Applications to jobs at the same time stand in the order the jobs were posted.

    1. Two open jobs at the same date and time; the first edited after the second
    2. A worker applies to the second, then to the first
    3. Open "My applications" as the worker
    4. Expect: the application to the first job first
    """
    first, second = two_jobs_at_the_same_time(employer)
    worker = make_worker()
    Application.objects.create(job=second, worker=worker, workers_offered=1)
    Application.objects.create(job=first, worker=worker, workers_offered=1)

    response = Visitor(worker).get("my_applications")

    assert [app.job for app in response.context["applications"]] == [first, second]
