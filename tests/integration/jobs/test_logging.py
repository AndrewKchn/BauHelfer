"""Integration tests: posting and cancelling a job are logged with ids only (#124)."""

import pytest

from apps.jobs.models import Application, Job
from tests.support.factories import (
    confirmed,
    form_data,
    make_employer,
    make_job,
    make_worker,
)
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(124)]


@pytest.fixture
def employer():
    """An employer with a company profile."""
    return make_employer("anna@example.com")


@pytest.fixture
def as_employer(employer):
    """A browser logged in as the employer."""
    return Visitor(employer)


def app_records(caplog):
    """The records our jobs app wrote, without Django's own ones."""
    return [r for r in caplog.records if r.name.startswith("apps.jobs")]


def test_posting_a_job_is_logged_with_its_id_and_the_employer_id(
    as_employer, employer, caplog
):
    """Posting a job writes one INFO record with the job id and the employer id.

    1. Log in as an employer and post a correctly filled job form
    2. Expect: one INFO record "Job created: job_id=<id> employer_id=<id>"
    3. Expect: the employer's email is in no record
    """
    as_employer.post("job_create", data=form_data())

    job = Job.objects.get()
    [record] = app_records(caplog)
    assert record.levelname == "INFO"
    assert record.getMessage() == (
        f"Job created: job_id={job.pk} employer_id={employer.pk}"
    )
    assert "anna@example.com" not in caplog.text


def test_invalid_job_form_is_not_logged(as_employer, caplog):
    """A form with errors saves nothing, so nothing is logged as created.

    1. Post the job form with an empty address
    2. Expect: no record from the jobs app
    """
    as_employer.post("job_create", data=form_data(address=""))

    assert app_records(caplog) == []


def test_cancelling_a_job_is_logged_with_its_id_and_the_employer_id(
    as_employer, employer, caplog
):
    """Cancelling a job writes one INFO record with the job id and the employer id.

    1. Log in as the owner and confirm the cancel of an open job
    2. Expect: one INFO record "Job cancelled: job_id=<id> employer_id=<id>"
    3. Expect: the employer's email is in no record
    """
    job = make_job(employer)

    as_employer.post("job_cancel", job.pk)

    [record] = app_records(caplog)
    assert record.levelname == "INFO"
    assert record.getMessage() == (
        f"Job cancelled: job_id={job.pk} employer_id={employer.pk}"
    )
    assert "anna@example.com" not in caplog.text


@pytest.mark.story(22)
def test_applying_is_logged_with_ids_and_without_the_message(employer, caplog):
    """Applying writes INFO records with ids only, never the message (#22 spec R7, D9).

    1. Log in as a worker who can apply and send the apply form with a message
    2. Expect: two INFO records:
       "Application created: application_id=<id> job_id=<id> worker_id=<id>", then the
       employer's email "Notification sent: kind=new_application application_id=<id>" (#27)
    3. Expect: the message and the worker's email are in no record
    """
    job = make_job(confirmed(employer))  # only a confirmed address gets the email (#27)
    worker = make_worker()

    Visitor(worker).apply(job, workers=2, message="Call me on 0176 1234567")

    application = Application.objects.get()
    created = (
        f"Application created: application_id={application.pk} job_id={job.pk} "
        f"worker_id={worker.pk}"
    )
    sent = f"Notification sent: kind=new_application application_id={application.pk}"
    records = [(r.levelname, r.getMessage()) for r in app_records(caplog)]
    assert records == [("INFO", created), ("INFO", sent)]
    assert "0176" not in caplog.text
    assert "ivan@example.com" not in caplog.text


@pytest.mark.story(22)
def test_refused_application_is_not_logged(employer, caplog):
    """A form with errors saves nothing, so nothing is logged as created (#22).

    1. Log in as a crew of 3 and send the apply form with 3 workers to a job for 2
    2. Expect: no record from the jobs app
    """
    job = make_job(employer)

    Visitor(make_worker()).apply(job, workers=3)

    assert app_records(caplog) == []
