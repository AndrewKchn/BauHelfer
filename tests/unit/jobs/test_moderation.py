"""Unit tests: a job removed by a moderator (#45, iteration 1).

Spec: docs/specs/moderation.md (D1-D4, D6, D7). The job page, "My jobs" and the admin action
through the browser are in tests/integration/jobs/test_moderation_views.py.
"""

import datetime

import pytest
from django.contrib import admin
from django.contrib.auth.models import AnonymousUser
from django.utils import timezone

from apps.jobs.models import Application, Job
from apps.jobs.views import MyApplicationsView, MyJobsView
from tests.support.factories import make_employer, make_job, make_worker

pytestmark = [pytest.mark.django_db, pytest.mark.story(45)]


@pytest.fixture
def employer():
    """An employer with a company profile."""
    return make_employer("anna@example.com")


@pytest.fixture
def removed_job(employer):
    """A job next week that a moderator has removed."""
    return make_job(employer, status=Job.Status.REMOVED)


def apply(job, email="ivan@example.com", status="pending"):
    """Save an application of a new worker to `job` in `status`."""
    taken = 1 if status == "accepted" else 0
    return Application.objects.create(
        job=job, worker=make_worker(email), status=status, workers_accepted=taken
    )


# The status (D1)


def test_removed_is_a_job_status():
    """A job can be "Removed by a moderator" (D1).

    1. Read the choices of Job.Status
    2. Expect: "removed", labelled "Removed by a moderator"
    """
    assert Job.Status.REMOVED == "removed"
    assert Job.Status.REMOVED.label == "Removed by a moderator"


def test_removed_job_is_not_in_the_job_list(removed_job, employer):
    """A removed job is not among the open jobs of the list and the map (D1).

    1. Save a removed job and an open one
    2. Ask Job.objects.open()
    3. Expect: only the open job
    """
    open_job = make_job(employer)

    assert list(Job.objects.open()) == [open_job]


# Who sees the page (D2)


def test_guest_does_not_see_a_removed_job(removed_job):
    """A guest with a shared link does not find a removed job (D2).

    1. Save a removed job
    2. Ask Job.objects.visible_to() for a guest
    3. Expect: no job
    """
    assert not Job.objects.visible_to(AnonymousUser()).exists()


def test_other_worker_does_not_see_a_removed_job(removed_job):
    """A worker who did not apply does not find a removed job (D2).

    1. Save a removed job and a worker without an application to it
    2. Ask Job.objects.visible_to() for that worker
    3. Expect: no job
    """
    stranger = make_worker("olga@example.com")

    assert not Job.objects.visible_to(stranger).exists()


def test_other_employer_does_not_see_a_removed_job(removed_job):
    """Another employer does not find a removed job (D2).

    1. Save a removed job of Anna and a second employer
    2. Ask Job.objects.visible_to() for the second employer
    3. Expect: no job
    """
    other = make_employer("bernd@example.com")

    assert not Job.objects.visible_to(other).exists()


def test_owner_sees_their_removed_job(removed_job, employer):
    """The employer still finds their removed job (D2).

    1. Save a removed job of Anna
    2. Ask Job.objects.visible_to() for Anna
    3. Expect: the job
    """
    assert list(Job.objects.visible_to(employer)) == [removed_job]


@pytest.mark.parametrize("status", ["pending", "accepted", "rejected", "withdrawn"])
def test_applicant_sees_a_removed_job(removed_job, status):
    """A worker who applied finds the removed job, whatever became of the application (D2).

    1. Save a removed job and a worker's application to it in this status
    2. Ask Job.objects.visible_to() for that worker
    3. Expect: the job
    """
    application = apply(removed_job, status=status)

    assert list(Job.objects.visible_to(application.worker)) == [removed_job]


@pytest.mark.parametrize("status", ["open", "filled", "done", "cancelled"])
def test_everyone_sees_a_job_that_is_not_removed(employer, status):
    """Only "removed" hides a job; every other status is seen by all, as before (D2).

    1. Save a job in this status
    2. Ask Job.objects.visible_to() for a guest
    3. Expect: the job
    """
    job = make_job(employer, status=status)

    assert list(Job.objects.visible_to(AnonymousUser())) == [job]


def test_applicants_do_not_repeat_the_owner_job(employer):
    """A job with several applications comes once, not once per application (D2).

    1. Save an open job with two applications
    2. Ask Job.objects.visible_to() for the employer
    3. Expect: the job once
    """
    job = make_job(employer)
    apply(job, "a@example.com")
    apply(job, "b@example.com")

    assert list(Job.objects.visible_to(employer)) == [job]


# Contacts and chat follow the status (D3)


def test_removed_job_hides_contacts(removed_job):
    """An accepted worker of a removed job sees no contacts and cannot write (D3).

    1. Save an accepted application to a removed job next week
    2. Expect: shows_contacts and chat_writable are False
    """
    application = apply(removed_job, status="accepted")

    assert not application.shows_contacts
    assert not application.chat_writable


def test_setting_the_status_back_shows_contacts_again(removed_job):
    """A moderator's mistake is undone by setting the status back (D3).

    1. Save an accepted application to a removed job next week
    2. Set the job's status back to "filled"
    3. Expect: shows_contacts is True again; the application was never changed
    """
    application = apply(removed_job, status="accepted")

    removed_job.status = Job.Status.FILLED
    removed_job.save()
    application.refresh_from_db()

    assert application.shows_contacts
    assert application.status == Application.Status.ACCEPTED


# The tabs (D4)


def test_removed_job_has_its_own_tab_in_my_jobs(removed_job):
    """A removed job is in the "removed" tab of "My jobs", even when it is over (D4).

    1. Save a removed job that was yesterday
    2. Expect: its tab is "removed", not "past"
    """
    removed_job.date = timezone.localdate() - datetime.timedelta(days=1)

    assert removed_job.tab == "removed"


def test_my_jobs_tabs_have_removed_after_cancelled():
    """The "removed" tab follows "cancelled" and is yellow, not red (D4).

    1. Read MyJobsView.tabs
    2. Expect: ("removed", "badge-warning") right after cancelled, before "past"
    """
    keys = [key for key, _colour in MyJobsView.tabs]

    assert ("removed", "badge-warning") in MyJobsView.tabs
    assert keys.index("removed") == keys.index("cancelled") + 1
    assert keys[-1] == "past"


@pytest.mark.parametrize(
    "status", ["pending", "accepted", "rejected", "closed", "withdrawn"]
)
def test_every_application_of_a_removed_job_is_removed(removed_job, status):
    """On "My applications" every application of a removed job is in "removed" (D7).

    1. Save an application in this status to a removed job next week
    2. Expect: its tab is "removed", the employer's word, not "cancelled"
    """
    application = apply(removed_job, status=status)

    assert application.tab == Job.Status.REMOVED


def test_my_applications_tabs_have_removed_after_cancelled():
    """The worker's "removed" tab follows "cancelled" and is yellow, as the employer's (D7).

    1. Read MyApplicationsView.tabs
    2. Expect: ("removed", "badge-warning") right after cancelled
    """
    keys = [key for key, _colour in MyApplicationsView.tabs]

    assert ("removed", "badge-warning") in MyApplicationsView.tabs
    assert keys.index("removed") == keys.index("cancelled") + 1


# The admin action (D6, changed by D20)


def test_job_admin_has_no_remove_action():
    """A job is removed on its own page with a reason, not by an action (D20, was D6).

    1. Ask the Job admin for its actions
    2. Expect: remove_jobs is not among them
    """
    job_admin = admin.site.get_model_admin(Job)

    assert "remove_jobs" not in (job_admin.actions or ())
