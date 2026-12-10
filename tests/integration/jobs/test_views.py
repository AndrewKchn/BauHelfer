"""Integration tests: the job pages through the Django test client (#16).

Each test goes through the whole stack: middleware, URL, view, form, template and database.
Spec: docs/specs/job-form.md (R5, R10-R15), acceptance criteria AC8-AC18.
"""

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse
from django.utils import dateformat
from pytest_django.asserts import assertContains, assertNotContains, assertRedirects

from apps.jobs.models import Job, JobStateError
from tests.support.factories import NEXT_WEEK, form_data, make_employer, make_job
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(16)]

User = get_user_model()


@pytest.fixture
def employer():
    """An employer with a company profile.

    English in the profile: since #29 a logged-in user sees the site in that language, and
    the tests read English texts. A test that needs another language sets it itself.
    """
    return make_employer("anna@example.com")


@pytest.fixture
def other_employer():
    """A second employer, who must not touch Anna's jobs."""
    return make_employer("boris@example.com")


@pytest.fixture
def as_employer(employer):
    """A browser logged in as the employer."""
    return Visitor(employer)


@pytest.fixture
def job(employer):
    """An open job of the employer."""
    return make_job(employer)


def page_urls(job):
    """The four job pages; edit and cancel point at `job`."""
    return [
        reverse("job_create"),
        reverse("my_jobs"),
        reverse("job_edit", args=[job.pk]),
        reverse("job_cancel", args=[job.pk]),
    ]


# Who may open the pages (R10, AC8)


def test_guest_is_sent_to_login(job):
    """A guest opening any job page is sent to the login page.

    1. Open each of the four job pages without logging in
    2. Expect: a redirect to login, which brings the guest back afterwards
    """
    for url in page_urls(job):
        response = Visitor().client.get(url)

        assertRedirects(response, f"{reverse('login')}?next={url}")


def test_worker_gets_403(job):
    """A worker opening any job page gets "403 Forbidden".

    1. Log in as a worker
    2. Open each of the four job pages
    3. Expect: status 403 on every page
    """
    worker = User.objects.create_user(
        email="ivan@example.com", password="x", role="worker"
    )

    for url in page_urls(job):
        assert Visitor(worker).client.get(url).status_code == 403, url


# Create (R11, AC9-AC12)


def test_employer_without_profile_is_sent_to_the_profile_form():
    """An employer without a company profile must fill it in before posting.

    1. Log in as an employer without a profile
    2. Open "Post a job"
    3. Expect: a redirect to the company profile form, with a message saying why
    """
    newcomer = User.objects.create_user(
        email="clara@example.com", password="x", role="employer"
    )

    response = Visitor(newcomer).get("job_create", follow=True)

    assertRedirects(response, reverse("employer_profile_edit"))
    assertContains(response, "company profile")


def test_job_gets_the_employers_language(as_employer, employer):
    """A posted job is written in the employer's own language; the form does not ask.

    1. Log in as an employer whose preferred language is Russian
    2. Open "Post a job": no language field
    3. Send a correctly filled job form
    4. Expect: the job's original language is Russian
    """
    employer.preferred_language = "ru"
    employer.save()
    # Translation (#32) starts from this language and corrects it if Claude finds another.
    response = as_employer.get("job_create")
    assertNotContains(response, 'name="original_language"')

    as_employer.post("job_create", data=form_data())

    assert Job.objects.get().original_language == "ru"


def test_employer_posts_a_job(as_employer, employer):
    """An employer posts a job; it is saved as theirs and open, and listed in "My jobs".

    1. Log in as an employer with a profile
    2. Send a correctly filled job form
    3. Expect: one job, owned by the employer, status open
    4. Expect: the employer lands on the job's edit page with "Job posted.", where photos
       can be added (changed in #64, docs/specs/job-photos.md D10; it was "My jobs")
    """
    response = as_employer.post("job_create", data=form_data(), follow=True)

    job = Job.objects.get()
    assert job.employer == employer
    assert job.status == Job.Status.OPEN
    assert job.address == "Leopoldstraße 50"
    assertRedirects(response, reverse("job_edit", args=[job.pk]) + "#photos")
    assertContains(response, "Job posted.")
    assertContains(response, "Leopoldstraße 50")


def test_posted_fields_for_owner_and_status_are_ignored(
    as_employer, employer, other_employer
):
    """Extra fields in the request cannot change the owner or the status.

    1. Log in as an employer
    2. Send a job form with employer = another user and status = filled added
    3. Expect: the job belongs to the logged-in employer and is open
    """
    data = form_data(employer=other_employer.pk, status="filled")

    as_employer.post("job_create", data=data)

    job = Job.objects.get()
    assert job.employer == employer
    assert job.status == Job.Status.OPEN


def test_invalid_job_is_not_saved(as_employer):
    """A job below the minimum wage is not saved, and the form says why.

    1. Log in as an employer
    2. Send a job form with an hourly rate of 5.00 €
    3. Expect: no job saved, the form is shown again with the minimum wage error
    """
    response = as_employer.post("job_create", data=form_data(hourly_rate="5.00"))

    assert response.status_code == 200
    assert not Job.objects.exists()
    assert "hourly_rate" in response.context["form"].errors


# Edit (R12, AC13-AC15)


def test_owner_edits_an_open_job(as_employer, employer, job):
    """The owner changes an open job; the change is saved and the owner stays.

    1. Log in as the employer who posted the job
    2. Open "Edit": the form shows the saved address
    3. Send the form with a new address
    4. Expect: the job has the new address, the same owner and language, and is still open
    """
    url = reverse("job_edit", args=[job.pk])
    assertContains(as_employer.client.get(url), "Lindwurmstraße 1")

    response = as_employer.client.post(url, form_data(address="Marienplatz 8"))

    assertRedirects(response, reverse("my_jobs"))
    job.refresh_from_db()
    assert job.address == "Marienplatz 8"
    assert job.employer == employer
    assert job.status == Job.Status.OPEN
    assert job.original_language == "de"  # kept, not replaced by the employer's "en"


@pytest.mark.parametrize("name", ["job_edit", "job_cancel"])
def test_other_employer_gets_404(other_employer, job, name):
    """Another employer cannot see, edit or cancel the job: for them it does not exist.

    1. Log in as a different employer
    2. Open the edit / cancel page of Anna's job, then send the form there
    3. Expect: 404 both times, and the job is unchanged
    """
    as_other_employer = Visitor(other_employer)
    url = reverse(name, args=[job.pk])

    assert as_other_employer.client.get(url).status_code == 404
    assert (
        as_other_employer.client.post(
            url, form_data(address="Marienplatz 8")
        ).status_code
        == 404
    )
    job.refresh_from_db()
    assert job.address == "Lindwurmstraße 1"
    assert job.status == Job.Status.OPEN


# A filled job can be cancelled since #37 (job-done.md D10): tested there.
@pytest.mark.parametrize(
    ("status", "name"),
    [
        ("filled", "job_edit"),
        ("done", "job_edit"),
        ("cancelled", "job_edit"),
        ("done", "job_cancel"),
        ("cancelled", "job_cancel"),
    ],
)
def test_job_that_is_not_open_gives_404(as_employer, employer, status, name):
    """Only open jobs can be edited, open and filled ones cancelled, even by their owner.

    1. Log in as the employer
    2. Open edit of their own filled / done / cancelled job, or cancel of a done /
       cancelled one
    3. Expect: 404
    """
    closed_job = make_job(employer, status=status)

    response = as_employer.get(name, closed_job.pk)

    assert response.status_code == 404


# Cancel (R13, AC16)


def test_cancel_page_asks_first(as_employer, job):
    """Opening "Cancel" only asks; the job is still open.

    1. Log in as the owner
    2. Open the cancel page of an open job
    3. Expect: a confirmation page naming the job, the job is still open
    """
    response = as_employer.get("job_cancel", job.pk)

    assertContains(response, "Demolition")
    assertContains(response, 'method="post"')
    job.refresh_from_db()
    assert job.status == Job.Status.OPEN


def test_owner_cancels_a_job(as_employer, job):
    """Confirming the cancel marks the job cancelled and keeps it in the database.

    1. Log in as the owner
    2. Confirm the cancel (POST)
    3. Expect: back on "My jobs" with a message; the job is cancelled, not deleted
    """
    response = as_employer.post("job_cancel", job.pk, follow=True)

    assertRedirects(response, reverse("my_jobs"))
    assertContains(response, "Job cancelled.")
    job.refresh_from_db()
    assert job.status == Job.Status.CANCELLED


@pytest.mark.story(28)
def test_job_cancelled_meanwhile_gets_404(as_employer, job, monkeypatch):
    """A cancel that lost the race to another tab gets the same 404 as a cancelled job.

    1. Make the job's cancel() raise JobStateError, as when another tab cancelled it
       between loading the job and cancelling it
    2. POST to its cancel URL as the owner
    3. Expect: 404, no "Job cancelled." message on the next page
    """

    def cancelled_meanwhile(self):
        raise JobStateError

    monkeypatch.setattr(Job, "cancel", cancelled_meanwhile)

    response = as_employer.post("job_cancel", job.pk)

    assert response.status_code == 404
    assertNotContains(as_employer.get("my_jobs"), "Job cancelled.")


# My jobs (R14, AC17)


def test_my_jobs_lists_only_own_jobs(as_employer, employer, other_employer):
    """ "My jobs" shows the employer's own jobs and no one else's.

    1. Save an open and a cancelled job of the employer and a job of another employer
    2. Open "My jobs"
    3. Expect: both own jobs with their status, not the other employer's job
    """
    make_job(employer, job_type="demolition")
    make_job(employer, job_type="carrying", status=Job.Status.CANCELLED)
    make_job(other_employer, job_type="painting")

    response = as_employer.get("my_jobs")

    assertContains(response, "Demolition")
    assertContains(response, "Carrying materials")
    assertContains(response, "Cancelled")
    assertNotContains(response, "Painting helper")


def test_my_jobs_offers_edit_and_cancel_for_open_jobs_only(as_employer, employer):
    """ "Edit" and "Cancel" links are shown for open jobs only.

    1. Save an open and a cancelled job of the employer
    2. Open "My jobs"
    3. Expect: edit and cancel links for the open job, none for the cancelled one
    """
    open_job = make_job(employer)
    cancelled_job = make_job(employer, status=Job.Status.CANCELLED)

    response = as_employer.get("my_jobs")

    assertContains(response, f'href="{reverse("job_edit", args=[open_job.pk])}"')
    assertContains(response, f'href="{reverse("job_cancel", args=[open_job.pk])}"')
    assertNotContains(response, reverse("job_edit", args=[cancelled_job.pk]))
    assertNotContains(response, reverse("job_cancel", args=[cancelled_job.pk]))


@pytest.mark.story(20)
def test_my_jobs_card_follows_the_mockup(as_employer, employer):
    """A job card in "My jobs" looks like the UI mockup.

    1. Save an open demolition job next week, 08:00, 6 hours, 2 workers, 20.00 €
    2. Open "My jobs"
    3. Expect: the title "Demolition", the date "<weekday> <day> <month>" on the line below
       (#20, my-jobs.md D9); time, hours, workers and rate in one line that wraps only
       between its parts; the district in a line of its own; the links "Edit" and
       "Cancel job"
    """
    make_job(employer)

    response = as_employer.get("my_jobs")

    date = dateformat.format(NEXT_WEEK, "D j M")
    assertContains(response, f'Demolition<span class="block">{date}</span>')
    # The short parts share one line; on a phone it may wrap only between them, never
    # inside one ("2 / workers"), so each is a no-wrap span.
    for part in ["08:00", "6 h", "2 workers", "20.00 €/h"]:
        assertContains(response, f'<span class="whitespace-nowrap">{part}')
    # The district has a line of its own and may wrap: the longest one has 52 characters
    # and would run out of the card if it could not.
    assertContains(response, ">Sendling</p>")
    assertNotContains(response, 'whitespace-nowrap">Sendling')
    assertContains(response, "Cancel job")


def test_post_form_follows_the_mockup(as_employer):
    """The "Post a job" form is sent with the "Publish job" button of the UI mockup.

    1. Log in as an employer
    2. Open "Post a job"
    3. Expect: a "Publish job" button
    """
    response = as_employer.get("job_create")

    assertContains(response, "Publish job")


def test_empty_my_jobs_invites_to_post(as_employer):
    """Without jobs, "My jobs" leads to "Post a job".

    1. Log in as an employer without jobs
    2. Open "My jobs"
    3. Expect: a link to the "Post a job" form
    """
    response = as_employer.get("my_jobs")

    assertContains(response, f'href="{reverse("job_create")}"')


# CSRF (spec R13: changes only through POST forms of our own pages)


@pytest.mark.parametrize("name", ["job_create", "job_edit", "job_cancel"])
def test_job_forms_need_the_csrf_token(employer, job, name):
    """Posting, editing and cancelling a job only work with the CSRF token of our page.

    1. Log in with a client that checks CSRF like a real browser
    2. Send the post / edit / cancel form without the token
    3. Expect: 403 Forbidden; no new job, the job is unchanged and still open
    """
    # The default test client skips the CSRF check, so the other tests cannot see it.
    # Without it, another site could post, change or cancel jobs of a logged-in as_other_employer.
    client = Client(enforce_csrf_checks=True)
    client.force_login(employer)
    url = reverse(name) if name == "job_create" else reverse(name, args=[job.pk])

    response = client.post(url, form_data(address="Marienplatz 8"))

    assert response.status_code == 403
    job.refresh_from_db()
    assert Job.objects.count() == 1
    assert job.address == "Lindwurmstraße 1"
    assert job.status == Job.Status.OPEN


@pytest.mark.parametrize("name", ["job_create", "job_edit", "job_cancel"])
def test_job_form_pages_carry_the_csrf_token(as_employer, job, name):
    """Every job page with a form puts the CSRF token into it.

    1. Log in as the employer
    2. Open the post / edit / cancel page
    3. Expect: the hidden csrfmiddlewaretoken field in every form of the page
    """
    # Catches a forgotten {% csrf_token %}: real browsers would then get 403 on submit.
    url = reverse(name) if name == "job_create" else reverse(name, args=[job.pk])

    response = as_employer.client.get(url)

    # One token in the header's language switcher (#29), one in the logout form of the
    # header menu, one in this page's form; the edit page also has the photo upload form
    # (#64, job-photos.md R15).
    tokens = 4 if name == "job_edit" else 3
    assertContains(response, 'name="csrfmiddlewaretoken"', count=tokens)


# Menu (R15, AC18)


def test_employer_menu_has_the_job_links(as_employer):
    """An employer's menu links to "Post a job" and "My jobs".

    1. Log in as an employer
    2. Open the home page
    3. Expect: both links in the menu
    """
    response = as_employer.get("home")

    assertContains(response, f'href="{reverse("job_create")}"')
    assertContains(response, f'href="{reverse("my_jobs")}"')


def test_worker_menu_has_no_job_links():
    """A worker's menu has no employer job links.

    1. Log in as a worker
    2. Open the home page
    3. Expect: no "Post a job" and no "My jobs" link
    """
    worker = User.objects.create_user(
        email="ivan@example.com", password="x", role="worker"
    )

    response = Visitor(worker).get("home")

    assertNotContains(response, "Post a job")
    assertNotContains(response, "My jobs")
