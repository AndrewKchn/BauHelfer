"""Unit tests: deleting one's account, the password check and the jobs in the way (#44).

Spec: docs/specs/account-deletion.md, iteration 2 (D4, D6). `AccountDeleteForm` asks for the
password; `jobs_in_the_way(user)` lists the accepted jobs still ahead that block the
deletion. The page itself is in the integration tests.
"""

import datetime

import pytest
from django.utils import timezone

from apps.accounts.deletion import jobs_in_the_way
from apps.accounts.forms import AccountDeleteForm
from apps.jobs.models import Application, Job
from tests.support.factories import make_employer, make_job, make_worker

pytestmark = [pytest.mark.django_db, pytest.mark.story(44)]

DAY = datetime.timedelta(days=1)


@pytest.fixture
def employer():
    """Anna, an employer."""
    return make_employer("anna@example.com")


@pytest.fixture
def worker():
    """Ivan, a worker; his password is "x" (factories.py)."""
    return make_worker("ivan@example.com")


def accepted(job, worker):
    """An accepted application of `worker` to `job`."""
    return Application.objects.create(
        job=job, worker=worker, workers_accepted=1, status=Application.Status.ACCEPTED
    )


# The password (D4)


def test_right_password_is_accepted(worker):
    """The user's own password confirms the deletion (D4).

    1. Fill the form with Ivan's password
    2. Expect: valid
    """
    form = AccountDeleteForm(worker, data={"password": "x"})

    assert form.is_valid()


def test_wrong_password_is_refused(worker):
    """Someone else holding the phone cannot delete the account (D4).

    1. Fill the form with a wrong password
    2. Expect: not valid, an error on the password field
    """
    form = AccountDeleteForm(worker, data={"password": "guess"})

    assert not form.is_valid()
    assert "password" in form.errors


def test_empty_password_is_refused(worker):
    """The password cannot be left out (D4).

    1. Send the form without a password
    2. Expect: not valid, an error on the password field
    """
    form = AccountDeleteForm(worker, data={})

    assert not form.is_valid()
    assert "password" in form.errors


# The jobs in the way (D6)


def test_workers_accepted_job_ahead_is_in_the_way(employer, worker):
    """An accepted job next week blocks the worker's deletion (D6).

    1. Ivan is accepted for Anna's job next week
    2. Expect: that job is in the way
    """
    job = make_job(employer, date=timezone.localdate() + 7 * DAY)
    accepted(job, worker)

    assert jobs_in_the_way(worker) == [job]


def test_pending_application_is_not_in_the_way(employer, worker):
    """An application nobody accepted yet goes with the account (D6, limitations).

    1. Ivan applied to Anna's job next week; she has not decided
    2. Expect: nothing in the way
    """
    job = make_job(employer, date=timezone.localdate() + 7 * DAY)
    Application.objects.create(job=job, worker=worker)

    assert jobs_in_the_way(worker) == []


def test_job_that_is_over_is_not_in_the_way(employer, worker):
    """A job whose day is over blocks nothing (D6, Job.is_over).

    1. Ivan was accepted for a job two days ago
    2. Expect: nothing in the way
    """
    job = make_job(employer, date=timezone.localdate() - 2 * DAY)
    accepted(job, worker)

    assert jobs_in_the_way(worker) == []


def test_job_started_today_is_in_the_way(employer, worker):
    """A job already started today blocks until its day is over (D6).

    1. Ivan is accepted for a job today from 00:00, one hour: started, the day not over
    2. Expect: that job is in the way
    """
    job = make_job(
        employer,
        date=timezone.localdate(),
        start_time=datetime.time(0, 0),
        hours=1,
    )
    accepted(job, worker)

    assert jobs_in_the_way(worker) == [job]


def test_job_marked_done_today_is_not_in_the_way(employer, worker):
    """A job the employer marked done is behind them, even on its own day (D6).

    1. Ivan worked on a job today; Anna marked it done
    2. Expect: nothing in the way
    """
    job = make_job(
        employer,
        date=timezone.localdate(),
        start_time=datetime.time(0, 0),
        hours=1,
        status=Job.Status.DONE,
        done_at=timezone.now(),
    )
    accepted(job, worker)

    assert jobs_in_the_way(worker) == []


def test_other_workers_job_is_not_in_the_way(employer, worker):
    """Only the user's own accepted jobs count (D6).

    1. Petr is accepted for Anna's job next week; Ivan is not on it
    2. Expect: nothing in Ivan's way
    """
    job = make_job(employer, date=timezone.localdate() + 7 * DAY)
    accepted(job, make_worker("petr@example.com"))

    assert jobs_in_the_way(worker) == []


def test_employers_job_with_accepted_workers_is_in_the_way_once(employer, worker):
    """An employer's job ahead with accepted workers blocks, listed once (D6).

    1. Anna's job next week has two accepted workers, Ivan and Petr
    2. Expect: the job is in Anna's way, once
    """
    job = make_job(employer, date=timezone.localdate() + 7 * DAY)
    accepted(job, worker)
    accepted(job, make_worker("petr@example.com"))

    assert jobs_in_the_way(employer) == [job]


def test_employers_job_without_accepted_workers_is_not_in_the_way(employer, worker):
    """An open job nobody was accepted for goes with the account (D6, limitations).

    1. Anna's job next week has one pending application
    2. Expect: nothing in Anna's way
    """
    job = make_job(employer, date=timezone.localdate() + 7 * DAY)
    Application.objects.create(job=job, worker=worker)

    assert jobs_in_the_way(employer) == []


def test_other_employers_job_is_not_in_the_way(employer, worker):
    """Only the employer's own jobs count (D6).

    1. Another employer's job next week has Ivan accepted; Anna has no job
    2. Expect: nothing in Anna's way
    """
    other = make_employer("office@huber.example")
    accepted(make_job(other, date=timezone.localdate() + 7 * DAY), worker)

    assert jobs_in_the_way(employer) == []


def test_jobs_in_the_way_are_in_date_order(employer, worker):
    """The page lists the jobs soonest first (D6).

    1. Ivan is accepted for jobs in two weeks, next week and in three weeks, saved in
       that order
    2. Expect: next week, two weeks, three weeks
    """
    middle = make_job(employer, date=timezone.localdate() + 14 * DAY)
    sooner = make_job(employer, date=timezone.localdate() + 7 * DAY)
    latest = make_job(employer, date=timezone.localdate() + 21 * DAY)
    for job in (middle, sooner, latest):
        accepted(job, worker)

    assert jobs_in_the_way(worker) == [sooner, middle, latest]
