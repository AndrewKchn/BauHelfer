"""Integration tests: the job page and who may post to "Apply", through the test client.

Each test goes through the whole stack: middleware, URL, view, template and database.
Ticket #19; the stub's body became the real application in #22 (test_application_views.py). Spec: docs/specs/job-detail.md (R1-R19), acceptance criteria AC2-AC14. AC1 is a
unit test in test_models.py. Photo files are in the in-memory storage (conftest.py).
"""

import datetime

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import dateformat, timezone
from pytest_django.asserts import (
    assertContains,
    assertNotContains,
    assertRedirects,
    assertTemplateUsed,
)

# The same helpers as the other job pages: an employer with a profile, a job next week.
from tests.support.factories import (
    NEXT_WEEK,
    detail_url,
    make_employer,
    make_job,
    make_worker,
)
from tests.support.photos import add_photos
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(19)]

User = get_user_model()

ADDRESS_HIDDEN = "The exact address is shown after the employer accepts you."


@pytest.fixture
def employer():
    """The employer who posted the job, with a company profile and a phone."""
    return make_employer("anna@example.com", name="Anna Huber", phone="+4917076543")


@pytest.fixture
def job(employer):
    """An open job next week, 08:00 for 6 hours, for 2 workers."""
    return make_job(employer)


@pytest.fixture
def worker():
    """A worker who can apply (profile and work permit, checked since #22)."""
    return make_worker()


@pytest.fixture
def other_employer():
    """An employer who did not post the job."""
    return make_employer("boris@example.com")


def apply_url(job):
    """Where the "Apply" button posts to."""
    return reverse("job_apply", args=[job.pk])


# Who may open the page (spec R1, R2, D1; AC2)


@pytest.mark.parametrize(
    "who", ["guest", "worker", "other employer"], ids=lambda who: who
)
def test_everyone_sees_the_job_page(job, worker, other_employer, who):
    """Guests, workers and other employers all get the job page (spec D1).

    1. Save an open job next week
    2. Open its page as a guest, a worker or another employer
    3. Expect: status 200, the detail template is used, the job is in the context
    """
    users = {"guest": None, "worker": worker, "other employer": other_employer}
    response = Visitor(users[who]).get("job_detail", job.pk)

    assert response.status_code == 200
    assert "jobs/job_detail.html" in [t.name for t in response.templates]
    assert response.context["job"] == job


def test_unknown_job_gives_404():
    """A job id that does not exist gives 404.

    1. Open /jobs/99999/ as a guest
    2. Expect: status 404
    """
    response = Visitor().get("job_detail", 99999)

    assert response.status_code == 404


# What the page shows (spec R4, R6; AC3)


def test_page_shows_all_job_details(employer):
    """The page shows type, rate, place, time, workers, description and who hires.

    1. Save a demolition job next week, 08:00 for 6 hours, 2 workers, 20.00 €/h, with a
       two-line description
    2. Open its page as a guest
    3. Expect: all of these are on the page, the description keeps its line break,
       the company name and its trade are shown
    """
    job = make_job(employer, description="Tear down a shed.\nBring gloves.")

    response = Visitor().get("job_detail", job.pk)

    assertContains(response, "Demolition")
    assertContains(response, "20.00 €/h")
    assertContains(response, "Sendling")
    assertContains(response, dateformat.format(NEXT_WEEK, "D j M"))
    assertContains(response, "08:00–14:00")
    assertContains(response, "(6 h)")
    assertContains(response, "Needs 2 workers")
    assertContains(response, "Tear down a shed.<br>Bring gloves.")
    assertContains(response, "Huber Bau GmbH")
    assertContains(response, employer.employer_profile.trade_names()[0])


def test_page_has_no_contact_details_of_the_employer(job):
    """Workers see who hires, but no phone or email (spec R6; AC10).

    1. Save a job of an employer with a phone
    2. Open its page as a guest
    3. Expect: the contact person's name is there, the phone and the email are not
    """
    response = Visitor().get("job_detail", job.pk)

    assertContains(response, "Anna Huber")
    assertNotContains(response, "+4917076543")
    assertNotContains(response, "anna@example.com")


def test_employer_without_profile_is_shown_by_name():
    """A job of an employer with no profile (made in the admin) shows the account's name.

    1. Save a job of an employer called "Karl Meier" who has no company profile
    2. Open its page as a guest
    3. Expect: status 200 and "Karl Meier" on the page
    """
    employer = User.objects.create_user(
        email="karl@example.com", password="x", role="employer", name="Karl Meier"
    )
    job = make_job(employer)

    response = Visitor().get("job_detail", job.pk)

    assert response.status_code == 200
    assertContains(response, "Karl Meier")


# The address (spec R5, D4; AC4)


def test_owner_sees_the_address(employer, job):
    """The employer who posted the job sees its exact address.

    1. Log in as the job's employer
    2. Open the job's page
    3. Expect: the address is there, the "shown after the employer accepts you" line is not
    """

    response = Visitor(employer).get("job_detail", job.pk)

    assertContains(response, "Lindwurmstraße 1")
    assertNotContains(response, ADDRESS_HIDDEN)


@pytest.mark.parametrize(
    "who", ["guest", "worker", "other employer"], ids=lambda who: who
)
def test_others_do_not_see_the_address(job, worker, other_employer, who):
    """Everyone but the job's employer sees the district only (spec D4).

    1. Open the job's page as a guest, a worker or another employer
    2. Expect: the address is not on the page; the "shown after the employer accepts you"
       line is
    """
    users = {"guest": None, "worker": worker, "other employer": other_employer}
    response = Visitor(users[who]).get("job_detail", job.pk)

    assertNotContains(response, "Lindwurmstraße")
    assertContains(response, ADDRESS_HIDDEN)


# Status (spec R3, D1, D2; AC5)


@pytest.mark.parametrize(
    ("status", "label"),
    [("cancelled", "Cancelled"), ("filled", "Filled"), ("done", "Done")],
)
def test_job_that_is_not_open_shows_its_status_and_no_apply(
    employer, worker, status, label
):
    """A cancelled, filled or done job keeps its page, with its status and no "Apply".

    1. Save a job next week with status cancelled / filled / done
    2. Open its page as a worker
    3. Expect: status 200, the status label is shown, no form posts to job_apply
    """
    job = make_job(employer, status=status)

    response = Visitor(worker).get("job_detail", job.pk)

    assert response.status_code == 200
    assertContains(response, label)
    assertNotContains(response, apply_url(job))


def test_open_job_that_has_started_shows_past_and_no_apply(employer, worker):
    """An open job whose day has passed is shown as "Past", without "Apply" (spec D2).

    1. Save an open job yesterday
    2. Open its page as a worker
    3. Expect: "Past" is shown, no form posts to job_apply
    """
    job = make_job(employer, date=timezone.localdate() - datetime.timedelta(days=1))

    response = Visitor(worker).get("job_detail", job.pk)

    assertContains(response, "Past")
    assertNotContains(response, apply_url(job))


def test_job_that_takes_no_applications_does_not_ask_for_workers(employer):
    """A cancelled job does not say "Needs 2 workers" (spec D10, found on the screenshots).

    1. Save a cancelled job next week for 2 workers
    2. Open its page as a guest
    3. Expect: "Needs 2 workers" is not on the page
    """
    job = make_job(employer, status="cancelled")

    response = Visitor().get("job_detail", job.pk)

    assertNotContains(response, "Needs 2 workers")


# Buttons by who looks (spec R8, D3, D5; AC6)


def test_worker_sees_apply_form(job, worker):
    """A worker gets the "Apply" form that posts to job_apply (the form itself: #22).

    1. Log in as a worker who can apply
    2. Open an open upcoming job's page
    3. Expect: a POST form to job_apply under "Apply"; no "Log in to apply"
    """

    response = Visitor(worker).get("job_detail", job.pk)

    assertContains(response, f'action="{apply_url(job)}#apply"')
    assertContains(response, "Apply")
    assertNotContains(response, "Log in to apply")


def test_guest_sees_log_in_to_apply(job):
    """A guest gets "Log in to apply", which comes back to the job after login.

    1. Open an open upcoming job's page as a guest
    2. Expect: a link to the login page with next= this job; no form to job_apply
    """
    response = Visitor().get("job_detail", job.pk)

    assertContains(response, "Log in to apply")
    assertContains(response, f'href="{reverse("login")}?next={detail_url(job)}"')
    assertNotContains(response, apply_url(job))


def test_other_employer_sees_no_apply_and_no_edit(job, other_employer):
    """An employer who did not post the job gets neither "Apply" nor "Edit".

    1. Log in as another employer
    2. Open the job's page
    3. Expect: no form to job_apply, no link to job_edit, no "Log in to apply"
    """

    response = Visitor(other_employer).get("job_detail", job.pk)

    assertNotContains(response, apply_url(job))
    assertNotContains(response, reverse("job_edit", args=[job.pk]))
    assertNotContains(response, "Log in to apply")


def test_owner_sees_edit_link(employer, job):
    """The job's employer gets an "Edit" link instead of "Apply".

    1. Log in as the job's employer
    2. Open the job's page
    3. Expect: a link to job_edit, no form to job_apply
    """

    response = Visitor(employer).get("job_detail", job.pk)

    assertContains(response, f'href="{reverse("job_edit", args=[job.pk])}"')
    assertNotContains(response, apply_url(job))


def test_owner_sees_no_edit_link_on_a_cancelled_job(employer):
    """A job that is not open cannot be edited, so there is no "Edit" link (spec R8).

    1. Log in as the employer of a cancelled job
    2. Open the job's page
    3. Expect: no link to job_edit
    """
    job = make_job(employer, status="cancelled")

    response = Visitor(employer).get("job_detail", job.pk)

    assertNotContains(response, reverse("job_edit", args=[job.pk]))


# Who may post to "Apply" (spec R9, D3; AC7). What a post does: #22,
# test_application_views.py.


def test_apply_refuses_get(job, worker):
    """The apply URL takes only POST.

    1. Log in as a worker
    2. GET the job's apply URL
    3. Expect: status 405
    """

    response = Visitor(worker).get("job_apply", job.pk)

    assert response.status_code == 405


def test_apply_sends_guest_to_login(job):
    """A guest who posts to the apply URL is sent to the login page.

    1. POST to the job's apply URL as a guest
    2. Expect: a redirect to the login page with next= the apply URL
    """
    response = Visitor().post("job_apply", job.pk)

    assertRedirects(
        response,
        f"{reverse('login')}?next={apply_url(job)}",
        fetch_redirect_response=False,
    )


def test_apply_refuses_employers(job, other_employer):
    """An employer cannot apply.

    1. Log in as an employer
    2. POST to the job's apply URL
    3. Expect: status 403
    """

    response = Visitor(other_employer).post("job_apply", job.pk)

    assert response.status_code == 403


def test_apply_gives_404_for_unknown_job(worker):
    """Applying to a job that does not exist gives 404.

    1. Log in as a worker
    2. POST to /jobs/99999/apply/
    3. Expect: status 404
    """

    response = Visitor(worker).post("job_apply", 99999)

    assert response.status_code == 404


# Links to the page (spec R10, R11, D6; AC8)


def test_job_list_card_links_to_the_job_page(job):
    """The job type on the home page's card links to the job page.

    1. Save an open job next week
    2. Open the home page as a guest
    3. Expect: a link to the job's page
    """
    response = Visitor().get("home")

    assertContains(response, f'href="{detail_url(job)}"')


def test_my_jobs_card_links_to_the_job_page(employer, job):
    """The job type on the employer's "My jobs" card links to the job page.

    1. Log in as the job's employer
    2. Open "My jobs"
    3. Expect: a link to the job's page
    """

    response = Visitor(employer).get("my_jobs")

    assertContains(response, f'href="{detail_url(job)}"')


def test_job_page_links_back_to_the_list(job):
    """The job page has a "← Jobs" link to the home page.

    1. Open the job's page as a guest
    2. Expect: a link to the home page with the text "Jobs"
    """
    response = Visitor().get("job_detail", job.pk)

    assertContains(response, f'href="{reverse("home")}"')
    assertContains(response, "← Jobs")


# Database queries (spec R12, R19; AC9, AC14)


@pytest.mark.parametrize("photos", [0, 1, 3])
def test_page_needs_three_queries(job, django_assert_num_queries, photos):
    """The job with its employer and profile in one query, all photos in a second one,
    the employer's rating in a third (#39, ratings.md R5).

    1. Give the job 0, 1 or 3 photos; its description is in English, the guest's
       language, so nothing is translated (since #32: test_job_translation_views.py
       counts the page with a translation)
    2. Open the job's page as a guest (no session, so no session query)
    3. Expect: exactly 3 database queries, whatever the number of photos
    """
    job.original_language = "en"
    job.save()
    add_photos(job, photos)

    with django_assert_num_queries(3):
        Visitor().get("job_detail", job.pk)


# Photos (spec R14-R18, D7-D9; AC11-AC13)


def test_carousel_shows_all_photos_in_order_with_counters(job):
    """A job with 3 photos shows all of them, big, in upload order, each with its counter.

    1. Give the job 3 photos
    2. Open its page as a guest
    3. Expect: the 3 stored photos (not the thumbnails) in upload order; "1 / 3", "2 / 3",
       "3 / 3"; the "Previous photo" and "Next photo" buttons; no placeholder
    """
    photos = add_photos(job, 3)

    response = Visitor().get("job_detail", job.pk)

    html = response.content.decode()
    positions = [html.index(photo.image.url) for photo in photos]
    assert positions == sorted(positions)
    assertNotContains(response, photos[0].thumbnail.url)
    for number in (1, 2, 3):
        assertContains(response, f"{number} / 3")
    assertContains(response, 'aria-label="Previous photo"')
    assertContains(response, 'aria-label="Next photo"')
    assertNotContains(response, "No photo")


def test_one_photo_has_no_buttons(job):
    """A single photo gets "1 / 1" and no buttons: there is nothing to scroll to.

    1. Give the job 1 photo
    2. Open its page as a guest
    3. Expect: the photo and "1 / 1"; no "Previous photo" or "Next photo" button
    """
    (photo,) = add_photos(job, 1)

    response = Visitor().get("job_detail", job.pk)

    assertContains(response, photo.image.url)
    assertContains(response, "1 / 1")
    assertNotContains(response, "Previous photo")
    assertNotContains(response, "Next photo")


def test_job_without_photos_shows_the_placeholder(job):
    """A job without photos shows the hard-hat placeholder instead of a carousel.

    1. Open the page of a job without photos as a guest
    2. Expect: the placeholder template with "No photo"; no counter, no buttons
    """
    response = Visitor().get("job_detail", job.pk)

    assertTemplateUsed(response, "jobs/_photo_placeholder.html")
    assertContains(response, "No photo")
    assertNotContains(response, " / ")
    assertNotContains(response, "Next photo")
