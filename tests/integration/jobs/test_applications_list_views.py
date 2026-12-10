"""Integration tests: the applications to a job, on the job page of its employer (#23).

Each test goes through the whole stack: middleware, URL, view, template and database.
Spec: docs/specs/applications-list.md, iteration 2 (R3, R4, R8, R10-R17, D5, D7, D11, D12,
D15-D18), acceptance criteria AC10 and AC12-AC18, AC20. Iteration 1's separate page was
replaced (D15); its access rules became "only the owner sees the list" (AC15). The worker
page is in tests/integration/accounts/test_worker_detail_views.py.
"""

import datetime

import pytest
from django.urls import reverse
from django.utils import dateformat, timezone
from pytest_django.asserts import assertContains, assertNotContains

from apps.accounts.models import WorkerProfile
from apps.jobs.models import Application
from tests.support.factories import make_employer, make_job, make_worker
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(23)]

# The section's heading: on the page only while the list is shown.
LIST = 'id="applications"'


@pytest.fixture
def employer():
    """The employer who posted the job."""
    return make_employer("anna@example.com")


@pytest.fixture
def as_employer(employer):
    """A browser logged in as the job's employer."""
    return Visitor(employer)


@pytest.fixture
def job(employer):
    """An open demolition job next week for 2 workers."""
    return make_job(employer)


def apply(job, email, name, **fields):
    """Save an application to `job` from a new crew of 3 called `name`."""
    worker = make_worker(email)
    worker.name = name
    worker.save()
    return Application.objects.create(job=job, worker=worker, **fields)


# What the owner sees (R3, R10, R13, D5, D16; AC14, AC16)


def test_owner_sees_each_application_with_the_workers_details(as_employer, job):
    """Every application shows who applied, what they offer and what they wrote.

    1. Save an application from Ivan, a crew of 3 (Gewerbe, work permit confirmed)
       bringing 2, with a message
    2. Open the job's page as its employer
    3. Expect: the list instead of the employer card, with the name, "2 workers", the
       legal status, the message in quotes, "Pending" and the day it was sent
    4. Expect: no crew size and no work-permit line: changed in #24
       (accept-reject.md D22, D23)
    """
    # In the employer's English: shown as written, not translated (#33, D10).
    application = apply(
        job,
        "ivan@example.com",
        "Ivan Petrenko",
        workers_offered=2,
        message="We are 3.",
        original_language="en",
    )
    WorkerProfile.objects.filter(user=application.worker).update(legal_status="gewerbe")

    response = as_employer.get("job_detail", job.pk)

    assertContains(response, LIST)
    assertNotContains(response, "Huber Bau GmbH")  # the employer card
    assertContains(response, "Ivan Petrenko")
    assertContains(response, "2 workers")
    assertNotContains(response, "Crew of 3")
    assertContains(response, "Self-employed (Gewerbe)")
    assertNotContains(response, "Work permit")
    assertContains(response, "“We are 3.”")
    assertContains(response, "Pending")
    sent = dateformat.format(timezone.localdate(), "j M")
    assertContains(response, f"Sent {sent}")


def test_page_shows_only_this_jobs_applications(as_employer, employer, job):
    """An application to another job of the same employer is not on the page.

    1. Save an application from Ivan to the job and one from Olga to another job of the
       same employer
    2. Open the first job's page
    3. Expect: Ivan and "Applications (1)", not Olga
    """
    apply(job, "ivan@example.com", "Ivan Petrenko")
    apply(make_job(employer), "olga@example.com", "Olga Popescu")

    response = as_employer.get("job_detail", job.pk)

    assertContains(response, "Ivan Petrenko")
    assertContains(response, "Applications (1)")
    assertNotContains(response, "Olga Popescu")


def test_newest_application_comes_first(as_employer, job):
    """The employer sees what is new at the top (spec D5).

    1. Save an application from Ivan, then a newer one from Olga
    2. Open the job's page
    3. Expect: "Applications (2)"; Olga comes before Ivan
    """
    older = apply(job, "ivan@example.com", "Ivan Petrenko")
    Application.objects.filter(pk=older.pk).update(
        created_at=timezone.now() - datetime.timedelta(hours=1)
    )
    apply(job, "olga@example.com", "Olga Popescu")

    response = as_employer.get("job_detail", job.pk)

    content = response.content.decode()
    assertContains(response, "Applications (2)")
    assert content.index("Olga Popescu") < content.index("Ivan Petrenko")


def test_page_without_applications_says_so(as_employer, job):
    """A job nobody applied to yet gets a short line instead of an empty list.

    1. Open the page of a job without applications as its employer
    2. Expect: "Applications (0)" and "No applications yet."
    """
    response = as_employer.get("job_detail", job.pk)

    assertContains(response, "Applications (0)")
    assertContains(response, "No applications yet.")


def test_unconfirmed_work_permit_is_shown(as_employer, job):
    """The employer sees when a worker has not confirmed the work permit.

    1. Save an application from a worker without the work-permit confirmation (possible
       when the admin removes it after applying)
    2. Open the job's page
    3. Expect: "Work permit not confirmed" (since #24 the only work-permit text, D23)
    """
    worker = make_worker("ivan@example.com", permit=False)
    Application.objects.create(job=job, worker=worker)

    response = as_employer.get("job_detail", job.pk)

    assertContains(response, "Work permit not confirmed")


def test_page_shows_no_contact_details(as_employer, job):
    """Phone and email stay hidden until the employer accepts the worker (#25).

    1. Save an application from Ivan, who has a phone number
    2. Open the job's page as its employer
    3. Expect: neither Ivan's email nor his phone is on the page
    """
    application = apply(job, "ivan@example.com", "Ivan Petrenko")
    application.worker.phone = "+49 151 2345678"
    application.worker.save()

    response = as_employer.get("job_detail", job.pk)

    assertContains(response, "Ivan Petrenko")
    assertNotContains(response, "ivan@example.com")
    assertNotContains(response, "2345678")


@pytest.mark.parametrize("status", ["filled", "done", "cancelled"])
def test_owner_sees_the_applications_in_every_job_status(as_employer, employer, status):
    """A job that is no longer open still shows its applications (spec D3).

    1. Save a filled / done / cancelled job with an application from Ivan
    2. Open its page as its employer
    3. Expect: Ivan's application
    """
    closed_job = make_job(employer, status=status)
    apply(closed_job, "ivan@example.com", "Ivan Petrenko")

    response = as_employer.get("job_detail", closed_job.pk)

    assertContains(response, "Ivan Petrenko")


# Only the owner sees the list (R14, D16; AC15)


def test_guest_sees_the_employer_card_and_no_list(job):
    """A guest sees the job page as before #23.

    1. Save an application from Ivan
    2. Open the job's page without logging in
    3. Expect: the employer card; no list and not Ivan's name
    """
    apply(job, "ivan@example.com", "Ivan Petrenko")

    response = Visitor().get("job_detail", job.pk)

    assertContains(response, "Huber Bau GmbH")
    assertNotContains(response, LIST)
    assertNotContains(response, "Ivan Petrenko")


def test_worker_who_applied_does_not_see_the_other_applicants(job):
    """A worker sees their own application, never who else applied (spec D16).

    1. Save applications from Ivan and Olga; log in as Ivan
    2. Open the job's page
    3. Expect: the employer card and "You applied"; no list and not Olga's name
    """
    ivan = apply(job, "ivan@example.com", "Ivan Petrenko").worker
    apply(job, "olga@example.com", "Olga Popescu")

    response = Visitor(ivan).get("job_detail", job.pk)

    assertContains(response, "Huber Bau GmbH")
    assertContains(response, "You applied")
    assertNotContains(response, LIST)
    assertNotContains(response, "Olga Popescu")


def test_other_employer_does_not_see_the_list(job):
    """Another employer sees the job as everyone does, without its applications.

    1. Save an application from Ivan to Anna's job
    2. Log in as Boris, another employer, and open the job's page
    3. Expect: the employer card; no list and not Ivan's name
    """
    apply(job, "ivan@example.com", "Ivan Petrenko")

    response = Visitor(make_employer("boris@example.com")).get("job_detail", job.pk)

    assertContains(response, "Huber Bau GmbH")
    assertNotContains(response, LIST)
    assertNotContains(response, "Ivan Petrenko")


# Queries (R16, D7; AC17)


def test_queries_do_not_grow_with_the_applications(as_employer, job):
    """The page loads all applications with their workers at once, not one query each.

    1. Save 1 application; count the owner's page's queries
    2. Save 2 more; count again
    3. Expect: the same number of queries (no "N+1")
    """
    apply(job, "ivan@example.com", "Ivan Petrenko")
    with_one = as_employer.count_queries("job_detail", job.pk)

    apply(job, "olga@example.com", "Olga Popescu")
    apply(job, "mehmet@example.com", "Mehmet Kaya")
    with_three = as_employer.count_queries("job_detail", job.pk)

    assert with_three == with_one


# The link to the worker page (R8; AC10)


def test_each_name_links_to_the_workers_page(as_employer, job):
    """The employer opens a worker's profile by tapping the name.

    1. Save applications from Ivan and Olga
    2. Open the job's page as its employer
    3. Expect: a link to each worker's page, with the worker's name as its text
    """
    ivan = apply(job, "ivan@example.com", "Ivan Petrenko").worker
    olga = apply(job, "olga@example.com", "Olga Popescu").worker

    response = as_employer.get("job_detail", job.pk)

    for worker in (ivan, olga):
        url = reverse("worker_detail", args=[worker.pk])
        assertContains(response, f'href="{url}"')
        assertContains(response, f">{worker.name}</a>")


# The mockup's look (R11, R12, D11-D13; AC12, AC13)


def test_each_application_has_an_avatar_with_initials(as_employer, job):
    """The avatar shows the worker's initials, as on the mockup.

    1. Save an application from Andrii Petrenko
    2. Open the job's page as its employer
    3. Expect: "AP" inside the avatar
    """
    apply(job, "andrii@example.com", "Andrii Petrenko")

    response = as_employer.get("job_detail", job.pk)

    assertContains(response, '<span aria-hidden="true">AP</span>')


def test_card_shows_only_the_jobs_skill(as_employer, job):
    """Only the skill this job needs is shown, not the worker's other skills (spec D12).

    1. Save an application from Ivan, who can do demolition and carrying, to a demolition
       job
    2. Open the job's page as its employer
    3. Expect: "✓ Demolition"; "Carrying materials" is not on the page
    """
    application = apply(job, "ivan@example.com", "Ivan Petrenko")
    WorkerProfile.objects.filter(user=application.worker).update(
        skills=["demolition", "carrying"]
    )

    response = as_employer.get("job_detail", job.pk)

    assertContains(response, "✓ Demolition")
    assertNotContains(response, "Carrying materials")
    assertNotContains(response, "No skill:")


# The grey badge: "−" for the eye, hidden words for a screen reader (D12).
MISSING_SKILL = (
    '<span class="sr-only">No skill:</span><span aria-hidden="true">−</span> Demolition'
)


def test_card_says_when_the_worker_lacks_the_jobs_skill(as_employer, job):
    """A worker without the job's skill gets the same badge, grey with "−" (spec D12).

    1. Save an application from Ivan, who can only carry, to a demolition job
    2. Open the job's page as its employer
    3. Expect: "− Demolition" with the hidden words "No skill:", and no "✓ Demolition"
    """
    application = apply(job, "ivan@example.com", "Ivan Petrenko")
    WorkerProfile.objects.filter(user=application.worker).update(skills=["carrying"])

    response = as_employer.get("job_detail", job.pk)

    assertContains(response, MISSING_SKILL)
    assertNotContains(response, "✓ Demolition")


# Navigation (R15, R17, D17, D18; AC18, AC20)


def test_top_link_goes_back_to_my_jobs_for_the_owner(as_employer, job):
    """The owner goes back to "My jobs", everyone else to the job list (spec D17).

    1. Open the job's page as its employer, then as a guest
    2. Expect: "← My jobs" to "My jobs" for the employer; "← Jobs" to the job list for
       the guest
    """
    owner_page = as_employer.get("job_detail", job.pk)
    guest_page = Visitor().get("job_detail", job.pk)

    assertContains(owner_page, f'href="{reverse("my_jobs")}" class="link link-hover')
    assertContains(owner_page, "← My jobs")
    assertContains(guest_page, f'href="{reverse("home")}" class="link link-hover')
    assertContains(guest_page, "← Jobs")


def test_separate_applications_page_is_gone(as_employer, job):
    """The list lives on the job page only; the old page and its link are removed (D15).

    1. Open /jobs/<pk>/applications/ as the job's employer, then "My jobs"
    2. Expect: 404 for the old page; no "Applications" link on "My jobs"
    """
    old_page = as_employer.client.get(f"/jobs/{job.pk}/applications/")
    my_jobs = as_employer.get("my_jobs")

    assert old_page.status_code == 404
    assertNotContains(my_jobs, ">Applications</a>")
