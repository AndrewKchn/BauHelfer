"""Unit tests: the rules behind the appeal pages (#45, iteration 3, part 2).

Spec: docs/specs/moderation.md (D16-D18, D23, D25). The login form names the blocked user,
the session mark lets them reach /blocked/ for 15 minutes, the appeal form, and the
header count for moderators. The pages themselves (/blocked/, the form on the removed
job's page, the header) are in tests/integration/accounts/test_appeal_views.py.
"""

import datetime

import pytest
from django.contrib.auth.models import AnonymousUser
from django.contrib.sessions.backends.db import SessionStore
from django.db import connection
from django.test import RequestFactory
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.accounts.context_processors import open_appeals
from apps.accounts.forms import AppealForm, LoginForm
from apps.accounts.models import Appeal, User
from apps.accounts.views import mark_blocked, marked_blocked_user
from tests.support.factories import confirmed, make_employer

pytestmark = [pytest.mark.django_db, pytest.mark.story(45)]

MINUTE = datetime.timedelta(minutes=1)


@pytest.fixture
def employer():
    """Anna, an employer with a confirmed address; her password is "x"."""
    return confirmed(make_employer("anna@example.com"))


@pytest.fixture
def moderator():
    """An admin who decides appeals."""
    return User.objects.create_superuser("mod@example.com", "x")


def login_form(password):
    """The login form filled with Anna's address and `password`, already checked."""
    form = LoginForm(data={"username": "anna@example.com", "password": password})
    form.is_valid()
    return form


def page_request(user=None):
    """A request with an empty session, from `user` or a guest."""
    request = RequestFactory().get("/")
    request.session = SessionStore()
    request.user = user or AnonymousUser()
    return request


def frozen_at(monkeypatch, moment):
    """Make timezone.now() return `moment`."""
    monkeypatch.setattr(timezone, "now", lambda: moment)


# The login form names the blocked user (D16)


def test_login_form_names_a_blocked_user_with_the_right_password(employer):
    """With the right password the form tells the view who is blocked (D16).

    1. Block Anna
    2. Check the login form with her right password
    3. Expect: the form is invalid and its blocked_user is Anna
    """
    employer.block(User.BlockReason.SPAM)

    form = login_form("x")

    assert not form.is_valid()
    assert form.blocked_user == employer


def test_login_form_names_nobody_with_a_wrong_password(employer):
    """A wrong password does not tell that the account is blocked (D13, D16).

    1. Block Anna
    2. Check the login form with a wrong password
    3. Expect: blocked_user is None
    """
    employer.block(User.BlockReason.SPAM)

    assert login_form("wrong").blocked_user is None


def test_login_form_names_nobody_who_is_not_blocked(employer):
    """An unconfirmed user is inactive too, but not blocked (D16).

    1. Make Anna inactive and unconfirmed, as after signing up
    2. Check the login form with her right password
    3. Expect: blocked_user is None
    """
    employer.is_active = False
    employer.email_verified_at = None
    employer.save()

    assert login_form("x").blocked_user is None


# The session mark (D16, D25)


def test_session_mark_names_the_blocked_user(employer):
    """The mark leads /blocked/ to the user who typed the right password (D16).

    1. Block Anna
    2. Mark the session with Anna
    3. Expect: the marked user is Anna
    """
    employer.block(User.BlockReason.SPAM)
    request = page_request()

    mark_blocked(request, employer)

    assert marked_blocked_user(request) == employer


def test_session_without_a_mark_names_nobody():
    """Without the mark /blocked/ knows nobody (D16).

    1. Take a fresh session
    2. Expect: the marked user is None
    """
    assert marked_blocked_user(page_request()) is None


def test_session_mark_lasts_15_minutes(employer, monkeypatch):
    """The mark works for 15 minutes, then it is gone (D25).

    1. Block Anna and mark the session at 10:00
    2. Ask at 10:14 and at 10:16
    3. Expect: Anna at 10:14, None at 10:16
    """
    employer.block(User.BlockReason.SPAM)
    request = page_request()
    start = timezone.now()
    frozen_at(monkeypatch, start)
    mark_blocked(request, employer)

    frozen_at(monkeypatch, start + 14 * MINUTE)
    before = marked_blocked_user(request)
    frozen_at(monkeypatch, start + 16 * MINUTE)
    after = marked_blocked_user(request)

    assert (before, after) == (employer, None)


def test_session_mark_ends_with_the_block(employer):
    """Once unblocked, the user just logs in: the mark names nobody (D19).

    1. Block Anna and mark the session
    2. Unblock her
    3. Expect: the marked user is None
    """
    employer.block(User.BlockReason.SPAM)
    request = page_request()
    mark_blocked(request, employer)

    employer.unblock()

    assert marked_blocked_user(request) is None


# The appeal form (D18)


def test_appeal_form_asks_why_it_is_a_mistake():
    """One field, "Why is this a mistake?" (D18).

    1. Make the appeal form
    2. Expect: only the field text, labelled "Why is this a mistake?"
    """
    form = AppealForm()

    assert list(form.fields) == ["text"]
    assert form.fields["text"].label == "Why is this a mistake?"


@pytest.mark.parametrize(
    ("text", "valid"),
    [("", False), ("x" * 2000, True), ("x" * 2001, False)],
    ids=["empty", "2000", "2001"],
)
def test_appeal_form_text_is_required_up_to_2000_characters(text, valid):
    """The text is required and at most 2000 characters (D18).

    1. Fill the form with an empty text, 2000 and 2001 characters
    2. Expect: only 2000 characters are valid
    """
    assert AppealForm(data={"text": text}).is_valid() is valid


# The header count (D23)


def test_moderator_sees_the_appeals_without_a_decision(employer, moderator):
    """Staff see how many appeals wait for a decision (D23).

    1. Save two appeals of Anna without a decision and one decided
    2. Ask the header count for the moderator
    3. Expect: 2
    """
    Appeal.objects.create(user=employer, text="First")
    Appeal.objects.create(user=employer, text="Second")
    Appeal.objects.create(user=employer, text="Done", decision=Appeal.Decision.REJECTED)

    assert open_appeals(page_request(moderator)) == {"open_appeals": 2}


def test_header_count_is_one_query(employer, moderator):
    """It runs on every page of a moderator: one query (D23).

    1. Save an appeal of Anna
    2. Ask the header count for the moderator
    3. Expect: one database query
    """
    Appeal.objects.create(user=employer, text="First")
    request = page_request(moderator)

    with CaptureQueriesContext(connection) as queries:
        open_appeals(request)

    assert len(queries) == 1


@pytest.mark.parametrize("who", ["guest", "employer"])
def test_others_see_no_count_and_ask_nothing(employer, who):
    """A guest or a user who is not staff: 0, without asking the database (D23).

    1. Save an appeal of Anna
    2. Ask the header count for a guest and for Anna
    3. Expect: 0 and no database query
    """
    Appeal.objects.create(user=employer, text="First")
    request = page_request(employer if who == "employer" else None)

    with CaptureQueriesContext(connection) as queries:
        count = open_appeals(request)

    assert (count, len(queries)) == ({"open_appeals": 0}, 0)


@pytest.mark.story(132)
def test_open_appeals_is_zero_for_a_request_without_user():
    """The moderators' header count works when a middleware stopped the request early.

    (#132, error-pages.md R11, D3: a foreign Host stops it in CommonMiddleware, and the
    400 page is still rendered with the request.)

    1. Build a request that never got `user`
    2. Ask the context processor for the open appeals
    3. Expect: 0, no error
    """
    request = RequestFactory().get("/")

    assert open_appeals(request) == {"open_appeals": 0}
