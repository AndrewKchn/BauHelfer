"""Integration tests: a job removed by a moderator, through the pages (#45, iteration 1).

Spec: docs/specs/moderation.md (D1-D4, D6, D7). Django test client: the job page, the job
list, applying, the chat, "My jobs", "My applications" and the admin action, with the
database. The rules themselves are in tests/unit/jobs/test_moderation.py.
"""

import pytest
from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.chat.models import Message
from apps.jobs.models import Application, Job
from tests.support.factories import make_employer, make_job, make_worker
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(45)]

User = get_user_model()

NOTICE = "A moderator removed this job."


@pytest.fixture
def employer():
    """Anna, an employer with a company profile."""
    return make_employer("anna@example.com")


@pytest.fixture
def removed_job(employer):
    """Anna's job next week, removed by a moderator."""
    return make_job(employer, status=Job.Status.REMOVED)


@pytest.fixture
def accepted(removed_job):
    """Ivan's application to the removed job, accepted before it was removed."""
    return Application.objects.create(
        job=removed_job,
        worker=make_worker("ivan@example.com"),
        status=Application.Status.ACCEPTED,
        workers_accepted=1,
    )


@pytest.fixture
def as_admin():
    """A superuser, logged in."""
    return Visitor(
        User.objects.create_superuser(email="admin@example.com", password="x")
    )


# The job page (D2)


def test_guest_gets_404_for_a_removed_job(removed_job):
    """A shared link to a removed job finds nothing (D2).

    1. A guest opens the page of a removed job
    2. Expect: 404
    """
    response = Visitor().get("job_detail", removed_job.pk)

    assert response.status_code == 404


def test_other_worker_gets_404_for_a_removed_job(removed_job):
    """A worker who did not apply does not see a removed job (D2).

    1. Olga, a worker without an application, opens the page of a removed job
    2. Expect: 404
    """
    response = Visitor(make_worker("olga@example.com")).get(
        "job_detail", removed_job.pk
    )

    assert response.status_code == 404


def test_owner_sees_the_removed_notice(removed_job, employer):
    """The employer still opens their job and is told it was removed (D2).

    1. Anna opens the page of her removed job
    2. Expect: 200, the notice and the status "Removed by a moderator"
    """
    response = Visitor(employer).get("job_detail", removed_job.pk)

    assert response.status_code == 200
    assert NOTICE in response.text
    assert "Removed by a moderator" in response.text


def test_applicant_sees_the_notice_but_no_address(accepted):
    """An accepted worker sees the removed job, but no longer its address (D2, D3).

    1. Ivan, accepted before the job was removed, opens its page
    2. Expect: 200, the notice, and the address is not on the page
    """
    response = Visitor(accepted.worker).get("job_detail", accepted.job.pk)

    assert response.status_code == 200
    assert NOTICE in response.text
    assert accepted.job.address not in response.text


def test_removed_job_is_not_in_the_job_list(removed_job, employer):
    """The job list shows only the open job, not the removed one (D1).

    1. Save a removed job and an open job with another description
    2. A guest opens the job list
    3. Expect: the open job's link is there, the removed one's is not
    """
    open_job = make_job(employer, description="Paint a fence.")

    response = Visitor().get("home")

    assert reverse("job_detail", args=[open_job.pk]) in response.text
    assert reverse("job_detail", args=[removed_job.pk]) not in response.text


def test_nobody_can_apply_to_a_removed_job(removed_job):
    """Sending the apply form to a removed job finds nothing, and nothing is saved (D2).

    1. Olga, a worker who can apply, sends the form to a removed job
    2. Expect: 404, no application
    """
    response = Visitor(make_worker("olga@example.com")).apply(removed_job, workers=1)

    assert response.status_code == 404
    assert not Application.objects.exists()


def test_chat_of_a_removed_job_takes_no_message(accepted):
    """The chat of a removed job can no longer be written (D3).

    1. Ivan, accepted before the job was removed, sends a chat message
    2. Expect: 404, no message saved
    """
    response = Visitor(accepted.worker).send(accepted, "Where do we meet?")

    assert response.status_code == 404
    assert not Message.objects.exists()


# The dashboards (D4)


def test_my_jobs_has_the_removed_tab(removed_job, employer):
    """ "My jobs" shows the removed job in its own tab (D4).

    1. Anna opens "My jobs"
    2. Expect: the tab "Removed by a moderator 1" and the link to the job
    """
    response = Visitor(employer).get("my_jobs")

    assert "Removed by a moderator 1" in response.text
    assert reverse("job_detail", args=[removed_job.pk]) in response.text


def test_my_applications_has_the_removed_tab(accepted):
    """ "My applications" has the employer's tab "Removed by a moderator" and says why (D7).

    1. Ivan opens "My applications"
    2. Expect: the tab "Removed by a moderator 1", no "Cancelled" tab, and the line
       "A moderator removed this job."
    """
    response = Visitor(accepted.worker).get("my_applications")

    assert "Removed by a moderator 1" in response.text
    assert "Cancelled 1" not in response.text
    assert NOTICE in response.text


# The admin action (D6)


def remove_in_admin(as_admin, *jobs):
    """Tick `jobs` on the admin job list and run "Remove selected jobs"."""
    return as_admin.client.post(
        reverse("admin:jobs_job_changelist"),
        {"action": "remove_jobs", "_selected_action": [job.pk for job in jobs]},
        follow=True,
    )


def test_admin_action_removes_the_ticked_jobs(as_admin, employer):
    """ "Remove selected jobs" removes the ticked jobs and only them (D6).

    1. Save three open jobs
    2. The admin ticks two and runs "Remove selected jobs"
    3. Expect: those two are "removed", the third is open; the page says "2 jobs removed."
    """
    first, second, untouched = (make_job(employer) for _ in range(3))

    response = remove_in_admin(as_admin, first, second)

    statuses = dict(Job.objects.values_list("pk", "status"))
    assert statuses == {
        first.pk: Job.Status.REMOVED,
        second.pk: Job.Status.REMOVED,
        untouched.pk: Job.Status.OPEN,
    }
    assert "2 jobs removed." in response.text


def test_admin_action_is_in_the_history(as_admin, employer):
    """The admin's history records who removed the job (D6).

    1. The admin removes one open job with the action
    2. Expect: one "changed" entry for the job, by the admin, naming the status
    """
    job = make_job(employer)

    remove_in_admin(as_admin, job)

    entry = LogEntry.objects.get(object_id=str(job.pk))
    assert entry.action_flag == CHANGE
    assert entry.user.email == "admin@example.com"
    assert "status" in entry.change_message


def test_admin_action_skips_removed_jobs(as_admin, removed_job):
    """A job removed already gets no second history entry (D6).

    1. The admin runs the action on a job that is removed already
    2. Expect: no history entry; the page says "0 jobs removed."
    """
    response = remove_in_admin(as_admin, removed_job)

    assert not LogEntry.objects.exists()
    assert "0 jobs removed." in response.text
