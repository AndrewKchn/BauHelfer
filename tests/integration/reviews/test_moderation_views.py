"""Integration tests: a moderator hides a review in the admin (#45, iteration 4).

Spec: docs/specs/moderation.md (D30). Django test client: the review admin's list, its two
actions and its read-only pages, then the profile and the job page that show the rating,
with the database. The rules themselves are in tests/unit/reviews/test_moderation.py.
"""

import datetime

import pytest
from django.utils import timezone
from pytest_django.asserts import assertContains, assertNotContains

from apps.accounts.models import User
from apps.jobs.models import Application, Job
from apps.reviews.models import Review
from tests.support.factories import make_employer, make_job, make_worker
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(45)]

DAY = datetime.timedelta(days=1)


@pytest.fixture
def employer():
    """Anna, who hires."""
    return make_employer("anna@example.com")


@pytest.fixture
def worker():
    """Ivan, who worked for Anna."""
    return make_worker("ivan@example.com")


@pytest.fixture
def work(employer, worker):
    """Ivan's accepted application to Anna's job, done yesterday: reviews are open."""
    job = make_job(
        employer,
        date=timezone.localdate() - 2 * DAY,
        status=Job.Status.DONE,
        done_at=timezone.now() - DAY,
    )
    return Application.objects.create(
        job=job, worker=worker, workers_accepted=1, status=Application.Status.ACCEPTED
    )


@pytest.fixture
def annas(work, employer, worker):
    """Anna's 1★ review of Ivan; Ivan rated her 4★, so both are visible."""
    Review.objects.create(application=work, author=worker, rating=4)
    return Review.objects.create(application=work, author=employer, rating=1)


@pytest.fixture
def as_moderator():
    """An admin who hides reviews."""
    return Visitor(User.objects.create_superuser(email="mod@example.com", password="x"))


def run_action(as_moderator, action, review):
    """Choose `review` in the admin's review list and run `action` on it."""
    return as_moderator.post(
        "admin:reviews_review_changelist",
        data={"action": action, "_selected_action": [review.pk]},
    )


# The two actions


def test_moderator_removes_a_review(as_moderator, annas, worker):
    """The "Remove from the site" action hides the review from Ivan's profile.

    1. Anna rated Ivan 1★, Ivan rated her back
    2. The moderator runs "Remove from the site" on Anna's review
    3. Expect: back to the list; the review has a date; Ivan's profile says "No reviews yet"
    """
    response = run_action(as_moderator, "remove", annas)

    assert response.status_code == 302
    annas.refresh_from_db()
    assert annas.removed_at is not None
    assertContains(Visitor(worker).get("worker_profile"), "No reviews yet")


def test_moderator_brings_a_review_back(as_moderator, annas, worker):
    """The "Bring back" action shows the review again.

    1. The moderator removes Anna's 1★ review of Ivan
    2. Then runs "Bring back" on it
    3. Expect: the review has no date; Ivan's profile shows "★ 1.0 (1 review)"
    """
    run_action(as_moderator, "remove", annas)

    run_action(as_moderator, "restore", annas)

    annas.refresh_from_db()
    assert annas.removed_at is None
    assertContains(Visitor(worker).get("worker_profile"), "★ 1.0 (1 review)")


def test_the_other_sides_review_stays(as_moderator, annas, employer):
    """Hiding Anna's review leaves Ivan's review of her on her job page.

    1. The moderator removes Anna's 1★ review of Ivan
    2. A guest opens a job of Anna's
    3. Expect: Anna's rating "★ 4.0 (1 review)" from Ivan is still there
    """
    run_action(as_moderator, "remove", annas)

    response = Visitor().get("job_detail", make_job(employer).pk)

    assertContains(response, "★ 4.0 (1 review)")


def test_author_still_sees_the_review_and_cannot_rate_again(
    as_moderator, annas, work, employer
):
    """Anna is not told: her job page still says what she gave, with no "Rate" button.

    1. The moderator removes Anna's 1★ review of Ivan, within the 14 days
    2. Anna opens her done job
    3. Expect: "Rated ★1", no link to rate Ivan again
    """
    run_action(as_moderator, "remove", annas)

    response = Visitor(employer).get("job_detail", work.job.pk)

    assertContains(response, "Rated ★1")
    assertNotContains(response, "Rate</a>")


# The read-only pages


def test_review_list_offers_the_two_actions(as_moderator, annas):
    """The list offers hiding and bringing back, not deleting.

    1. The moderator opens the review list
    2. Expect: "Remove from the site" and "Bring back", no "Delete selected"
    """
    response = as_moderator.get("admin:reviews_review_changelist")

    assertContains(response, "Remove from the site")
    assertContains(response, "Bring back")
    assertNotContains(response, "Delete selected")


def test_review_page_is_read_only(as_moderator, annas):
    """A review's page shows it but does not save changes.

    1. The moderator opens Anna's review, then posts 5★ to it
    2. Expect: "View review" on the page; the post is refused (403), the rating stays 1
    """
    page = as_moderator.get("admin:reviews_review_change", annas.pk)
    posted = as_moderator.post(
        "admin:reviews_review_change", annas.pk, data={"rating": 5}
    )

    assertContains(page, "View review")
    assert posted.status_code == 403
    annas.refresh_from_db()
    assert annas.rating == 1


def test_review_cannot_be_added_or_deleted(as_moderator, annas):
    """There is no page to add a review or delete one.

    1. The moderator opens the add page and the delete page of Anna's review
    2. Expect: both refused (403); the review is still there
    """
    added = as_moderator.get("admin:reviews_review_add")
    deleted = as_moderator.post(
        "admin:reviews_review_delete", annas.pk, data={"post": "yes"}
    )

    assert added.status_code == 403
    assert deleted.status_code == 403
    assert Review.objects.filter(pk=annas.pk).exists()
