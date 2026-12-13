"""Integration tests: a user blocked by a moderator, through the pages (#45, iteration 2).

Spec: docs/specs/moderation.md (D8, D10, D12, D13, D15). Django test client: the login page,
a session that was open before the block, the confirmation link, the employer's job page,
accepting, the chat and the user's admin page, with the database. The rules themselves are
in tests/unit/accounts/test_blocking.py.
"""

import pytest
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from pytest_django.asserts import assertContains, assertNotContains

from apps.accounts.models import User
from apps.accounts.tokens import email_verification_token
from apps.chat.models import Message
from apps.jobs.models import Application
from tests.support.factories import make_employer, make_job, make_worker
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(45)]


@pytest.fixture
def employer():
    """Anna, an employer with a company profile; her password is "x"."""
    return make_employer("anna@example.com")


@pytest.fixture
def job(employer):
    """Anna's open job next week."""
    return make_job(employer)


@pytest.fixture
def worker():
    """Ivan, a worker who can apply."""
    return make_worker("ivan@example.com")


@pytest.fixture
def pending(job, worker):
    """Ivan's pending application to Anna's job."""
    return Application.objects.create(job=job, worker=worker)


@pytest.fixture
def moderator():
    """An admin who blocks users."""
    return User.objects.create_superuser(email="mod@example.com", password="x")


# Login (D8, D13)


def test_blocked_user_reads_the_reason_after_the_login(client, employer):
    """A blocked user learns why, with the right password (D13; on /blocked/ since D16).

    1. Block Anna for fraud
    2. Log in on the login page with her right password
    3. Expect: /blocked/ with "Your account was blocked by a moderator. Reason: Fraud."
       and Anna is not logged in
    """
    employer.block(User.BlockReason.FRAUD)

    response = client.post(
        reverse("login"), {"username": "anna@example.com", "password": "x"}, follow=True
    )

    assert response.redirect_chain == [(reverse("blocked"), 302)]
    assertContains(response, "Your account was blocked by a moderator. Reason: Fraud.")
    assert "_auth_user_id" not in client.session


def test_open_session_ends_after_the_block(employer):
    """A user logged in before the block is out on the next page (D8).

    1. Anna is logged in and opens "My jobs"
    2. A moderator blocks her
    3. She opens "My jobs" again
    4. Expect: first 200, then a redirect to the login page
    """
    as_anna = Visitor(employer)
    assert as_anna.get("my_jobs").status_code == 200

    employer.block(User.BlockReason.SPAM)
    response = as_anna.get("my_jobs")

    assert response.status_code == 302
    assert response.url.startswith(reverse("login"))


def test_confirmation_link_does_not_activate_a_blocked_user(client):
    """An old confirmation link does not let a blocked user in (D8).

    1. Anna signs up without confirming; a moderator blocks her
    2. She opens her confirmation link and presses "Confirm"
    3. Expect: "not valid" page; Anna still inactive and not logged in
    """
    employer = make_employer("anna@example.com", is_active=False)
    uidb64 = urlsafe_base64_encode(force_bytes(employer.pk))
    token = email_verification_token.make_token(employer)
    employer.block(User.BlockReason.FAKE_PROFILE)

    response = client.post(reverse("verify_email", args=[uidb64, token]))

    employer.refresh_from_db()
    assert response.status_code == 200
    assert response.context["validlink"] is False
    assert employer.is_active is False
    assert "_auth_user_id" not in client.session


# The employer's job page and accepting (D10)


def test_employer_sees_blocked_instead_of_accept(employer, pending, worker):
    """The application of a blocked worker says "Blocked" and has no Accept (D10).

    1. Ivan applied to Anna's job; a moderator blocks Ivan
    2. Anna opens her job page
    3. Expect: "Blocked" on the application; no Accept form, Reject still there
    """
    worker.block(User.BlockReason.HARASSMENT)

    response = Visitor(employer).get("job_detail", pending.job.pk)

    assertContains(response, ">Blocked</span>")
    assertNotContains(response, reverse("application_accept", args=[pending.pk]))
    assertContains(response, reverse("application_reject", args=[pending.pk]))


def test_employer_sees_accept_for_a_worker_not_blocked(employer, pending):
    """Without a block the Accept form is there (D10).

    1. Ivan applied to Anna's job
    2. Anna opens her job page
    3. Expect: the Accept form, no "Blocked"
    """
    response = Visitor(employer).get("job_detail", pending.job.pk)

    assertContains(response, reverse("application_accept", args=[pending.pk]))
    assertNotContains(response, ">Blocked</span>")


def test_accepting_a_blocked_worker_gets_404(employer, pending, worker):
    """A POST to Accept for a blocked worker is refused (D10).

    1. Ivan applied to Anna's job; a moderator blocks Ivan
    2. Anna sends the Accept form anyway
    3. Expect: 404; the application still pending
    """
    worker.block(User.BlockReason.HARASSMENT)

    response = Visitor(employer).post("application_accept", pending.pk)

    pending.refresh_from_db()
    assert response.status_code == 404
    assert pending.status == Application.Status.PENDING


def test_chat_closes_when_the_worker_is_blocked(employer, job, worker):
    """The employer cannot write to an accepted worker who was blocked (D10, D14).

    1. Ivan is accepted for Anna's job; a moderator blocks Ivan
    2. Anna writes in their chat
    3. Expect: 404, no message saved
    """
    application = Application.objects.create(
        job=job, worker=worker, status="accepted", workers_accepted=1
    )
    worker.block(User.BlockReason.FRAUD)

    response = Visitor(employer).send(application, "Are you coming?")

    assert response.status_code == 404
    assert not Message.objects.exists()


# The admin page (D12, D15)


def test_admin_page_has_the_block_section(moderator, employer):
    """A moderator finds the reason and the note on a user's admin page (D12).

    1. The moderator opens Anna's admin page
    2. Expect: a reason select with "Illegal work" and a note field
    """
    response = Visitor(moderator).get("admin:accounts_user_change", employer.pk)

    assertContains(response, 'name="blocked_reason"')
    assertContains(response, "Illegal work")
    assertContains(response, 'name="blocked_note"')


def test_own_admin_page_has_no_reason_select(moderator):
    """A moderator's own admin page shows the reason as text only (D15).

    1. The moderator opens their own admin page
    2. Expect: no reason select, the note field still there
    """
    response = Visitor(moderator).get("admin:accounts_user_change", moderator.pk)

    assertNotContains(response, 'name="blocked_reason"')
    assertContains(response, 'name="blocked_note"')
