"""Unit tests: a review hidden by a moderator (#45, iteration 4).

Spec: docs/specs/moderation.md (D30). The review admin's pages are in
tests/integration/reviews/test_moderation_views.py.
"""

import datetime
from zoneinfo import ZoneInfo

import pytest
from django.contrib import admin
from django.test import RequestFactory
from django.utils import timezone

from apps.accounts.export import export_data
from apps.accounts.models import User
from apps.jobs.models import Application, Job
from apps.reviews.models import NO_RATING, Review
from tests.support.factories import make_employer, make_job, make_worker

pytestmark = [pytest.mark.django_db, pytest.mark.story(45)]

# A fixed "now": 14 December 2026, 10:00 in Munich, within the 14 days of the work.
NOW = datetime.datetime(2026, 12, 14, 10, 0, tzinfo=ZoneInfo("Europe/Berlin"))
DAY = datetime.timedelta(days=1)


@pytest.fixture(autouse=True)
def frozen_now(monkeypatch):
    """Fix the clock at NOW, so the test does not depend on when it runs."""
    monkeypatch.setattr(timezone, "now", lambda: NOW)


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
    """Ivan's accepted application to Anna's job, done three days ago."""
    job = make_job(
        employer,
        date=(NOW - 4 * DAY).date(),
        status=Job.Status.DONE,
        done_at=NOW - 3 * DAY,
    )
    return Application.objects.create(
        job=job, worker=worker, workers_accepted=1, status=Application.Status.ACCEPTED
    )


def review(application, author, rating):
    """Save a review of `application` by `author`."""
    return Review.objects.create(application=application, author=author, rating=rating)


@pytest.fixture
def both_rated(work, employer, worker):
    """Anna gave Ivan 1 star, Ivan gave Anna 4; both are visible (reviews.md R6)."""
    return review(work, employer, 1), review(work, worker, 4)


# The date and the two actions


def test_new_review_is_not_removed(work, employer):
    """A review starts shown.

    1. Anna rates Ivan
    2. Expect: removed_at is empty
    """
    assert review(work, employer, 3).removed_at is None


def test_remove_sets_the_date(both_rated):
    """remove() hides the chosen reviews with the time it happened.

    1. Anna and Ivan rate each other
    2. Remove Anna's review through the queryset
    3. Expect: Anna's review has removed_at = now; Ivan's has none
    """
    annas, ivans = both_rated

    Review.objects.filter(pk=annas.pk).remove()

    annas.refresh_from_db()
    ivans.refresh_from_db()
    assert annas.removed_at == NOW
    assert ivans.removed_at is None


def test_remove_again_keeps_the_first_date(both_rated, monkeypatch):
    """Removing a removed review again does not move its date.

    1. Remove Anna's review
    2. A day later, remove it again
    3. Expect: removed_at is still the first time
    """
    annas, _ivans = both_rated
    Review.objects.filter(pk=annas.pk).remove()
    monkeypatch.setattr(timezone, "now", lambda: NOW + DAY)

    Review.objects.filter(pk=annas.pk).remove()

    annas.refresh_from_db()
    assert annas.removed_at == NOW


def test_restore_clears_the_date(both_rated):
    """restore() brings a hidden review back.

    1. Remove Anna's review
    2. Restore it
    3. Expect: removed_at is empty again
    """
    annas, _ivans = both_rated
    Review.objects.filter(pk=annas.pk).remove()

    Review.objects.filter(pk=annas.pk).restore()

    annas.refresh_from_db()
    assert annas.removed_at is None


# What a hidden review changes


def test_visible_leaves_out_a_removed_review(both_rated):
    """A removed review is not visible; the other side's review still is.

    1. Anna and Ivan rate each other
    2. Remove Anna's review
    3. Expect: visible() holds only Ivan's review (the hidden one still counts as
       "the other side has rated"); is_visible says the same
    """
    annas, ivans = both_rated

    Review.objects.filter(pk=annas.pk).remove()

    assert list(Review.objects.visible()) == [ivans]
    annas.refresh_from_db()
    assert annas.is_visible is False
    assert ivans.is_visible is True


def test_rating_leaves_out_a_removed_review(both_rated, worker):
    """The removed review no longer counts in the rating.

    1. Anna gives Ivan 1 star, then her review is removed
    2. Expect: Ivan has no rating
    """
    annas, _ivans = both_rated

    Review.objects.filter(pk=annas.pk).remove()

    assert Review.objects.rating_of(worker) == NO_RATING


def test_author_of_a_removed_review_cannot_rate_again(both_rated, work, employer):
    """The author cannot write a new review in its place.

    1. Remove Anna's review, within the 14 days
    2. Expect: can_review is False for Anna
    """
    annas, _ivans = both_rated

    Review.objects.filter(pk=annas.pk).remove()

    assert not work.can_review(employer)


def test_export_keeps_the_written_review_drops_the_one_about_me(
    both_rated, employer, worker
):
    """The author's export still has the review; the rated one's export does not.

    1. Remove Anna's review of Ivan
    2. Export Anna's data and Ivan's data
    3. Expect: Anna's "reviews_written" has it; Ivan's "reviews_about_me" is empty
    """
    annas, _ivans = both_rated

    Review.objects.filter(pk=annas.pk).remove()

    assert len(export_data(employer)["reviews_written"]) == 1
    assert export_data(worker)["reviews_about_me"] == []


# The admin


def review_admin():
    """The admin class of Review, as /admin/ uses it."""
    return admin.site.get_model_admin(Review)


@pytest.fixture
def moderator_request():
    """A request by a superuser to the review list."""
    request = RequestFactory().get("/admin/reviews/review/")
    request.user = User.objects.create_superuser("mod@example.com", "x")
    return request


def test_review_admin_list():
    """The review list shows the review, its author, the stars and whether it is hidden.

    1. Read list_display and list_filter of the Review admin
    2. Expect: the review, author, rating, created_at, removed_at; filtered by rating
       and removed_at
    """
    assert review_admin().list_display == (
        "__str__",
        "author",
        "rating",
        "created_at",
        "removed_at",
    )
    assert review_admin().list_filter == ("rating", "removed_at")


def test_review_admin_actions(moderator_request):
    """The moderator removes and brings back reviews; nothing deletes them.

    1. Ask the Review admin for its actions
    2. Expect: "remove" and "restore", no "delete_selected"
    """
    assert list(review_admin().get_actions(moderator_request)) == ["remove", "restore"]


def test_review_admin_cannot_add_change_or_delete(moderator_request):
    """A review is not written, changed or deleted in the admin (reviews.md D6).

    1. Ask the Review admin for the superuser's permissions
    2. Expect: no add, no change, no delete; the page is read-only
    """
    model_admin = review_admin()

    assert not model_admin.has_add_permission(moderator_request)
    assert not model_admin.has_change_permission(moderator_request)
    assert not model_admin.has_delete_permission(moderator_request)
