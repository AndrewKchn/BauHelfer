"""Unit tests: a user blocked by a moderator (#45, iteration 2).

Spec: docs/specs/moderation.md (D8-D15). The admin page, the login page and the job page
through the browser are in tests/integration/accounts/test_blocking_views.py.
"""

import pytest
from django.contrib import admin
from django.contrib.admin.utils import flatten_fieldsets
from django.test import RequestFactory
from django.utils import timezone

from apps.accounts.admin import UserAdmin
from apps.accounts.forms import LoginForm
from apps.accounts.models import User
from apps.jobs.models import Application, Job
from apps.jobs.notifications import notify_new_application
from tests.support.factories import confirmed, make_employer, make_job, make_worker

pytestmark = [pytest.mark.django_db, pytest.mark.story(45)]


@pytest.fixture
def employer():
    """Anna, an employer with a confirmed address; her password is "x"."""
    return confirmed(make_employer("anna@example.com"))


@pytest.fixture
def worker():
    """Ivan, a worker with a confirmed address."""
    return confirmed(make_worker("ivan@example.com"))


@pytest.fixture
def moderator():
    """An admin who blocks users."""
    return User.objects.create_superuser("mod@example.com", "x")


def accepted(job, worker):
    """Save `worker`'s accepted application to `job`."""
    return Application.objects.create(
        job=job, worker=worker, status="accepted", workers_accepted=1
    )


# The fields (D8, D9, D11)


def test_block_reasons():
    """The reasons a moderator chooses from (D11).

    1. Read the choices of User.BlockReason
    2. Expect: fraud, illegal work, harassment, spam, fake profile, other, in this order
    """
    assert [value for value, _ in User.BlockReason.choices] == [
        "fraud",
        "illegal_work",
        "harassment",
        "spam",
        "fake_profile",
        "other",
    ]
    assert User.BlockReason.ILLEGAL_WORK.label == "Illegal work"


def test_new_user_is_not_blocked(worker):
    """A new account has no block (D8).

    1. Create a worker
    2. Expect: no blocked_at, no reason, no note, is_blocked False
    """
    assert worker.blocked_at is None
    assert worker.blocked_reason == ""
    assert worker.blocked_note == ""
    assert worker.is_blocked is False


# block() and unblock() (D8, D10)


def test_block_sets_the_date_the_reason_and_logs_out(worker):
    """Blocking saves when and why, and makes the account inactive (D8, D9).

    1. Block Ivan for fraud
    2. Read him again from the database
    3. Expect: blocked_at set, reason "fraud", is_active False, is_blocked True
    """
    worker.block(User.BlockReason.FRAUD)

    worker.refresh_from_db()
    assert worker.blocked_at is not None
    assert worker.blocked_reason == "fraud"
    assert worker.is_active is False
    assert worker.is_blocked is True


@pytest.mark.parametrize(
    ("status", "after"),
    [
        ("open", "removed"),
        ("filled", "removed"),
        ("done", "done"),
        ("cancelled", "cancelled"),
    ],
)
def test_block_removes_the_open_and_filled_jobs(employer, status, after):
    """Blocking an employer removes their open and filled jobs, not the finished ones (D10).

    1. Save a job of Anna in `status`
    2. Block Anna
    3. Expect: an open or filled job is "removed"; a done or cancelled one keeps its status
    """
    job = make_job(employer, status=status)

    employer.block(User.BlockReason.ILLEGAL_WORK)

    job.refresh_from_db()
    assert job.status == after


def test_block_leaves_other_employers_jobs(employer):
    """Only the blocked user's jobs are removed (D10).

    1. Save an open job of Anna and one of Max
    2. Block Anna
    3. Expect: Max's job is still open
    """
    make_job(employer)
    other = make_job(make_employer("max@example.com"))

    employer.block(User.BlockReason.SPAM)

    other.refresh_from_db()
    assert other.status == Job.Status.OPEN


def test_unblock_clears_the_block_but_not_the_jobs(employer):
    """Unblocking lets the user in again; the removed jobs stay removed (D10, D12).

    1. Save an open job of Anna and block her
    2. Unblock her
    3. Expect: no blocked_at, no reason, is_active True; the job is still "removed"
    """
    job = make_job(employer)
    employer.block(User.BlockReason.FRAUD)

    employer.unblock()

    employer.refresh_from_db()
    job.refresh_from_db()
    assert employer.blocked_at is None
    assert employer.blocked_reason == ""
    assert employer.is_active is True
    assert job.status == Job.Status.REMOVED


# Login (D13)


def login_form(password):
    """The login form filled with Anna's address and `password`."""
    return LoginForm(data={"username": "anna@example.com", "password": password})


def test_blocked_user_with_the_right_password_reads_the_reason(employer):
    """The right password shows the block and its reason (D13).

    1. Block Anna for fraud
    2. Log in with her right password
    3. Expect: the form is invalid with "Your account was blocked by a moderator. Reason: Fraud."
    """
    employer.block(User.BlockReason.FRAUD)

    form = login_form("x")

    assert not form.is_valid()
    assert form.non_field_errors() == [
        "Your account was blocked by a moderator. Reason: Fraud."
    ]


def test_blocked_user_with_a_wrong_password_gets_the_usual_error(employer):
    """A wrong password does not tell that the account is blocked (D13).

    1. Block Anna
    2. Log in with a wrong password
    3. Expect: "Wrong email or password."
    """
    employer.block(User.BlockReason.FRAUD)

    form = login_form("wrong")

    assert not form.is_valid()
    assert form.non_field_errors() == ["Wrong email or password."]


def test_blocked_unconfirmed_user_reads_the_block_not_the_hint():
    """A blocked account with an unconfirmed address reads the block (D8, D13).

    1. Create Anna without confirming her address, block her
    2. Log in with her right password
    3. Expect: the block text, not "Please confirm your email first"
    """
    employer = make_employer("anna@example.com")
    employer.block(User.BlockReason.FAKE_PROFILE)

    form = login_form("x")

    assert not form.is_valid()
    assert form.non_field_errors() == [
        "Your account was blocked by a moderator. Reason: Fake profile."
    ]


# The confirmation link (D8)


def test_blocked_user_gets_no_confirmation_link():
    """ "Send the link again" does nothing for a blocked account (D8).

    1. Create Anna without confirming her address, block her
    2. Ask can_get_verification_email()
    3. Expect: False
    """
    employer = make_employer("anna@example.com")
    employer.block(User.BlockReason.SPAM)

    assert employer.can_get_verification_email() is False


# Contacts and emails (D10, D14)


def test_contacts_hidden_when_the_worker_is_blocked(employer, worker):
    """An accepted worker who is blocked no longer sees or shows contacts (D10, D14).

    1. Accept Ivan for Anna's job
    2. Block Ivan
    3. Expect: shows_contacts False
    """
    application = accepted(make_job(employer), worker)

    worker.block(User.BlockReason.HARASSMENT)

    application.refresh_from_db()
    assert application.shows_contacts is False


def test_contacts_hidden_when_the_employer_is_blocked(employer, worker):
    """The workers of a blocked employer no longer see the phone and address (D10, D14).

    1. Accept Ivan for Anna's job
    2. Mark Anna blocked without touching her job (as if the job were done)
    3. Expect: shows_contacts False
    """
    application = accepted(make_job(employer), worker)

    User.objects.filter(pk=employer.pk).update(blocked_at=timezone.now())

    application = Application.objects.get(pk=application.pk)
    assert application.shows_contacts is False


def test_contacts_shown_when_nobody_is_blocked(employer, worker):
    """Without a block the rule of #26 stays (D14).

    1. Accept Ivan for Anna's job
    2. Expect: shows_contacts True
    """
    application = accepted(make_job(employer), worker)

    assert application.shows_contacts is True


def test_no_email_to_a_blocked_user(employer, worker, mailoutbox):
    """A blocked recipient gets no notification (D10).

    1. Save Ivan's application to Anna's job
    2. Block Anna (her account only: the job stays open for this test)
    3. Send the "new application" email
    4. Expect: nothing sent
    """
    application = Application.objects.create(job=make_job(employer), worker=worker)
    User.objects.filter(pk=employer.pk).update(blocked_at=timezone.now())
    application = Application.objects.select_related("job__employer").get(
        pk=application.pk
    )

    notify_new_application(RequestFactory().get("/"), application)

    assert mailoutbox == []


# The admin page (D12, D15)


def save_in_admin(moderator, user, reason, note=""):
    """Save `user`'s admin page with `reason`, as a moderator does (D12)."""
    model_admin = UserAdmin(User, admin.site)
    request = RequestFactory().post("/")
    request.user = moderator
    old_reason = user.blocked_reason
    user.blocked_reason = reason
    user.blocked_note = note
    form = model_admin.get_form(request, user)(instance=user)
    form.changed_data = ["blocked_reason"] if reason != old_reason else []
    model_admin.save_model(request, user, form, change=True)
    user.refresh_from_db()


def test_choosing_a_reason_in_admin_blocks(moderator, employer):
    """A reason on the user's admin page blocks them and removes their jobs (D10, D12).

    1. Save an open job of Anna
    2. Save Anna's admin page with the reason "illegal work" and a note
    3. Expect: Anna blocked with that reason and note, inactive; her job removed
    """
    job = make_job(employer)

    save_in_admin(moderator, employer, "illegal_work", note="Cash only ad, 3 reports.")

    job.refresh_from_db()
    assert employer.is_blocked is True
    assert employer.blocked_reason == "illegal_work"
    assert employer.blocked_note == "Cash only ad, 3 reports."
    assert employer.is_active is False
    assert job.status == Job.Status.REMOVED


def test_clearing_the_reason_in_admin_unblocks(moderator, employer):
    """An empty reason on the admin page unblocks (D12).

    1. Block Anna
    2. Save her admin page with an empty reason
    3. Expect: Anna not blocked and active again
    """
    employer.block(User.BlockReason.SPAM)

    save_in_admin(moderator, employer, "")

    assert employer.is_blocked is False
    assert employer.is_active is True


def test_saving_without_changing_the_reason_keeps_the_date(moderator, employer):
    """Saving the page again does not move the block's date (D12).

    1. Block Anna and remember blocked_at
    2. Save her admin page with the same reason and a new note
    3. Expect: blocked_at unchanged, the new note saved
    """
    employer.block(User.BlockReason.SPAM)
    employer.refresh_from_db()
    blocked_at = employer.blocked_at

    save_in_admin(moderator, employer, "spam", note="Second report.")

    assert employer.blocked_at == blocked_at
    assert employer.blocked_note == "Second report."


def test_admin_shows_the_block_fields(moderator, employer):
    """The user's admin page has the reason, the note and the date (D9, D12).

    1. Ask the sections (fieldsets) of Anna's admin page, as the page shows them
    2. Expect: blocked_reason, blocked_note and blocked_at among them; the date read-only
    """
    model_admin = UserAdmin(User, admin.site)
    request = RequestFactory().get("/")
    request.user = moderator

    fields = flatten_fieldsets(model_admin.get_fieldsets(request, employer))
    readonly = model_admin.get_readonly_fields(request, employer)

    assert {"blocked_reason", "blocked_note", "blocked_at"} <= set(fields)
    assert "blocked_at" in readonly


def test_moderator_cannot_block_themselves(moderator, employer):
    """The reason is read-only on the moderator's own page (D15).

    1. Ask the read-only fields of the moderator's own page and of Anna's
    2. Expect: blocked_reason read-only on the own page only
    """
    model_admin = UserAdmin(User, admin.site)
    request = RequestFactory().get("/")
    request.user = moderator

    assert "blocked_reason" in model_admin.get_readonly_fields(request, moderator)
    assert "blocked_reason" not in model_admin.get_readonly_fields(request, employer)
