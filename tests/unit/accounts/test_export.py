"""Unit tests: the personal-data export, what goes into the file and what does not (#44).

Spec: docs/specs/account-deletion.md, iteration 1 (D2, D3, D9, D11). `export_data(user)`
builds the dict that the export view sends as JSON; the view is in the integration tests.
D2's rule: the file holds everything the user sees about their own activity on the site,
no more.
"""

import datetime
import json

import pytest
from django.utils import timezone

from apps.accounts.export import export_data
from apps.chat.models import Message
from apps.jobs.models import Application, Job
from apps.reviews.models import EmployerTag, Review, WorkerTag
from tests.support.factories import make_employer, make_job, make_worker
from tests.support.photos import add_photos

pytestmark = [pytest.mark.django_db, pytest.mark.story(44)]

DAY = datetime.timedelta(days=1)


@pytest.fixture
def employer():
    """Anna, a private person who posts jobs (no company: the site shows her name)."""
    user = make_employer("anna@example.com", name="Anna Huber", phone="+49 176 1234567")
    user.employer_profile.company_name = ""
    user.employer_profile.save()
    return user


@pytest.fixture
def worker():
    """Ivan, a worker with a crew of 3."""
    user = make_worker("ivan@example.com")
    user.name = "Ivan Petrenko"
    user.save()
    return user


def accepted(job, worker, **fields):
    """An accepted application of `worker` to `job`."""
    values = {"workers_accepted": 1, "status": Application.Status.ACCEPTED, **fields}
    return Application.objects.create(job=job, worker=worker, **values)


def done_application(employer, worker):
    """`worker`'s application to a job of `employer` done yesterday: open for reviews."""
    job = make_job(
        employer,
        date=timezone.localdate() - 2 * DAY,
        status=Job.Status.DONE,
        done_at=timezone.now() - DAY,
    )
    return accepted(job, worker)


def write(application, sender, text):
    """Save a chat message of `sender` in the chat of `application`."""
    return Message.objects.create(
        application=application, sender=sender, text=text, original_language="en"
    )


def review(application, author, rating, tags=()):
    """Save a review of `application` by `author`."""
    return Review.objects.create(
        application=application, author=author, rating=rating, tags=list(tags)
    )


# The account and the profile (D2, D11)


def test_worker_gets_account_and_profile(worker):
    """A worker's file starts with their account and worker profile (D2).

    1. Export Ivan's data
    2. Expect: his email, name, role and language; his team size, skills, languages and
       legal status as codes (D9); no employer profile
    """
    data = export_data(worker)

    assert data["account"]["email"] == "ivan@example.com"
    assert data["account"]["name"] == "Ivan Petrenko"
    assert data["account"]["role"] == "worker"
    assert data["account"]["preferred_language"] == worker.preferred_language
    assert data["worker_profile"] == {
        "team_size": 3,
        "skills": ["demolition"],
        "languages": ["de"],
        "legal_status": "minijob",
    }
    assert data["employer_profile"] is None


def test_employer_gets_account_and_profile(employer):
    """An employer's file has their phone and employer profile (D2).

    1. Export Anna's data
    2. Expect: her phone; her company name (empty) and trades; no worker profile
    """
    data = export_data(employer)

    assert data["account"]["phone"] == "+49 176 1234567"
    assert data["employer_profile"] == {"company_name": "", "trades": ["demolition"]}
    assert data["worker_profile"] is None


def test_password_is_not_exported(worker):
    """The password hash is not personal data the user can use; it stays out.

    1. Export Ivan's data
    2. Expect: no "password" key in the account, and the hash nowhere in the file
    """
    data = export_data(worker)

    assert "password" not in data["account"]
    assert worker.password not in json.dumps(data)


def test_user_without_role_gets_only_the_account():
    """A user who never chose a role has only an account (D11).

    1. Export the data of a user with no role
    2. Expect: the account; no profiles; empty lists of jobs, applications and reviews
    """
    user = make_worker("new@example.com", profile=False)
    user.role = ""
    user.save()

    data = export_data(user)

    assert data["account"]["email"] == "new@example.com"
    assert data["worker_profile"] is None
    assert data["employer_profile"] is None
    assert data["jobs"] == []
    assert data["applications"] == []
    assert data["reviews_written"] == []
    assert data["reviews_about_me"] == []


# A worker's applications and chats (D2)


def test_worker_gets_applications_with_job_and_employer(employer, worker):
    """Each application names its job and the employer, as "My applications" does (D2).

    1. Ivan applies to Anna's job with a message
    2. Export Ivan's data
    3. Expect: one application with his message and status, the job's type, date and
       place, and Anna's name as the employer
    """
    job = make_job(employer)
    Application.objects.create(job=job, worker=worker, message="We are three.")

    [application] = export_data(worker)["applications"]

    assert application["message"] == "We are three."
    assert application["status"] == "pending"
    assert application["job"]["job_type"] == "demolition"
    assert application["job"]["date"] == job.date.isoformat()
    assert application["job"]["place"] == "sendling"
    assert application["job"]["employer"] == "Anna Huber"


def test_employer_is_named_by_company(worker):
    """An employer with a company is shown by the company name, as on the site (D2).

    1. Ivan applies to a job of Huber Bau GmbH
    2. Export Ivan's data
    3. Expect: the employer is "Huber Bau GmbH"
    """
    company = make_employer("office@huber.example")
    Application.objects.create(job=make_job(company), worker=worker)

    [application] = export_data(worker)["applications"]

    assert application["job"]["employer"] == "Huber Bau GmbH"


def test_chat_holds_both_sides(employer, worker):
    """A chat is exported whole: the user's messages and the other person's (D2).

    1. Ivan writes in the chat of his accepted application; Anna answers
    2. Export Ivan's data
    3. Expect: both messages, oldest first, each with the sender's name and its text
    """
    application = accepted(make_job(employer), worker)
    write(application, worker, "Where is the key?")
    write(application, employer, "With the neighbour.")

    [exported] = export_data(worker)["applications"]

    assert [(m["from"], m["text"]) for m in exported["chat"]] == [
        ("Ivan Petrenko", "Where is the key?"),
        ("Anna Huber", "With the neighbour."),
    ]


def test_worker_does_not_get_others_applications(employer, worker):
    """Another worker's application to the same job stays out (D2).

    1. Ivan and Petr apply to the same job of Anna
    2. Export Ivan's data
    3. Expect: only Ivan's application
    """
    job = make_job(employer)
    Application.objects.create(job=job, worker=worker, message="Ivan here.")
    other = make_worker("petr@example.com")
    Application.objects.create(job=job, worker=other, message="Petr here.")

    applications = export_data(worker)["applications"]

    assert [a["message"] for a in applications] == ["Ivan here."]


# An employer's jobs (D2, D3)


def test_employer_gets_jobs_with_applications_and_chat(employer, worker):
    """An employer's jobs hold the applications to them and their chats (D2).

    1. Anna posts a job; Ivan applies and is accepted; they write in the chat
    2. Export Anna's data
    3. Expect: the job with its address and description; Ivan's application with his
       name and message; the chat with both messages
    """
    job = make_job(employer, address="Lindwurmstraße 1")
    application = accepted(job, worker, message="We are three.")
    write(application, worker, "Where is the key?")
    write(application, employer, "With the neighbour.")

    [exported] = export_data(employer)["jobs"]

    assert exported["address"] == "Lindwurmstraße 1"
    assert exported["description"] == "Tear down a garden shed."
    [received] = exported["applications"]
    assert received["worker"] == "Ivan Petrenko"
    assert received["message"] == "We are three."
    assert [m["text"] for m in received["chat"]] == [
        "Where is the key?",
        "With the neighbour.",
    ]


def test_employer_does_not_get_others_jobs(employer):
    """Another employer's job stays out (D2).

    1. Anna and another employer each post a job
    2. Export Anna's data
    3. Expect: only Anna's job
    """
    make_job(employer, description="Anna's shed.")
    make_job(make_employer("office@huber.example"), description="Other job.")

    jobs = export_data(employer)["jobs"]

    assert [j["description"] for j in jobs] == ["Anna's shed."]


def test_photos_are_links(employer):
    """A job's photos are their URLs, not the files (D3).

    1. Anna's job has two photos
    2. Export Anna's data
    3. Expect: the job's "photos" are the two image URLs, oldest first
    """
    job = make_job(employer)
    photos = add_photos(job, 2)

    [exported] = export_data(employer)["jobs"]

    assert exported["photos"] == [photo.image.url for photo in photos]


# Reviews (D2)


def test_reviews_written_and_about_me(employer, worker):
    """The user's own reviews, and the visible reviews about them (D2).

    1. Ivan and Anna rate each other on a done job, so both reviews are visible
    2. Export Ivan's data
    3. Expect: his review of Anna with her name, stars and tags; hers of him with her
       name, stars and tags
    """
    application = done_application(employer, worker)
    review(application, worker, 5, [EmployerTag.PAID_ON_TIME])
    review(application, employer, 4, [WorkerTag.ON_TIME])

    data = export_data(worker)

    [written] = data["reviews_written"]
    assert (written["about"], written["rating"], written["tags"]) == (
        "Anna Huber",
        5,
        ["paid_on_time"],
    )
    [about_me] = data["reviews_about_me"]
    assert (about_me["by"], about_me["rating"], about_me["tags"]) == (
        "Anna Huber",
        4,
        ["on_time"],
    )


def test_hidden_review_about_me_stays_out(employer, worker):
    """A review the site still hides from the user is not in their file (D2; reviews.md D3).

    1. Anna rates Ivan on a job done yesterday; Ivan has not rated her yet
    2. Export Ivan's data
    3. Expect: no review about him
    """
    application = done_application(employer, worker)
    review(application, employer, 2)

    assert export_data(worker)["reviews_about_me"] == []


def test_workers_review_does_not_name_the_worker(employer, worker):
    """A worker's review is shown without their name, so the employer's file too (D2).

    1. Ivan and Anna rate each other
    2. Export Anna's data
    3. Expect: the review about her is by "Worker" (Ivan works with a crew of 3, so
       "Crew of 3"), not by Ivan's name
    """
    application = done_application(employer, worker)
    review(application, worker, 5)
    review(application, employer, 4)

    [about_me] = export_data(employer)["reviews_about_me"]

    assert about_me["by"] == "Crew of 3"


# The file (D9)


def test_export_can_be_written_as_json(employer, worker):
    """Every value is plain JSON: dates and times as ISO strings, money as a string (D9).

    1. Anna's job with an accepted application, a chat message and photos
    2. Export Anna's data and write it with json.dumps
    3. Expect: no error; the job's date reads back as its ISO date
    """
    job = make_job(employer)
    application = accepted(job, worker)
    write(application, worker, "Hello.")
    add_photos(job, 1)

    text = json.dumps(export_data(employer))

    assert json.loads(text)["jobs"][0]["date"] == job.date.isoformat()
