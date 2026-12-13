"""Integration tests: appeals through the pages (#45, iteration 3, part 2).

Spec: docs/specs/moderation.md (D16-D19, D21-D23, D26). Django test client: the login of a
blocked user, /blocked/ with its form and the moderator's answer, the appeal on a removed
job's page, and the moderators' header count, with the database. The rules themselves are
in tests/unit/accounts/test_appeal_pages.py and test_appeals.py.
"""

import pytest
from django.urls import reverse
from pytest_django.asserts import assertContains, assertNotContains, assertRedirects

from apps.accounts.models import Appeal, User
from apps.jobs.models import Application, Job
from tests.support.factories import make_employer, make_job, make_worker
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(45)]


@pytest.fixture
def employer():
    """Anna, an employer; her password is "x"."""
    return make_employer("anna@example.com")


@pytest.fixture
def blocked(employer):
    """Anna, blocked for spam."""
    employer.block(User.BlockReason.SPAM)
    return employer


@pytest.fixture
def moderator():
    """An admin who decides appeals."""
    return User.objects.create_superuser(email="mod@example.com", password="x")


@pytest.fixture
def removed_job(employer):
    """Anna's job, removed by a moderator as misleading."""
    job = make_job(employer)
    job.remove(Job.RemovalReason.MISLEADING)
    return job


def log_in(client, email="anna@example.com"):
    """Type `email` and the right password on the login page."""
    return client.post(reverse("login"), {"username": email, "password": "x"})


def blocked_page(client):
    """Log in as blocked Anna: the session gets its mark; then the /blocked/ page."""
    log_in(client)
    return client.get(reverse("blocked"))


# /blocked/ (D16-D19)


def test_blocked_login_leads_to_the_appeal_form(client, blocked):
    """The right password of a blocked account opens /blocked/ with the form (D16).

    1. Log in as blocked Anna
    2. Expect: a redirect to /blocked/; there the reason and "Send appeal"; Anna is not
       logged in
    """
    response = log_in(client)

    assertRedirects(response, reverse("blocked"))
    page = client.get(reverse("blocked"))
    assertContains(page, "Reason: Spam.")
    assertContains(page, "Send appeal")
    assert "_auth_user_id" not in client.session


def test_blocked_page_without_the_login_goes_to_the_login(client, blocked):
    """Nobody reaches another's reason by the address (D16).

    1. Open /blocked/ without logging in
    2. Expect: a redirect to the login page
    """
    response = client.get(reverse("blocked"))

    assertRedirects(response, reverse("login"))


def test_blocked_page_is_never_cached(client, blocked):
    """One person's reason must not stay in a shared computer's cache (D25).

    1. Open /blocked/ as blocked Anna
    2. Expect: Cache-Control says no-store
    """
    response = blocked_page(client)

    assert "no-store" in response["Cache-Control"]


def test_blocked_user_sends_an_appeal(client, blocked):
    """The appeal is saved, the page says when, the form is gone (D17).

    1. Log in as blocked Anna
    2. Send "It was not spam." on /blocked/
    3. Expect: one appeal of Anna without a job; the page reads "You appealed on" and
       "A moderator will answer here.", without "Send appeal"
    """
    log_in(client)

    response = client.post(
        reverse("blocked"), {"text": "It was not spam."}, follow=True
    )

    appeal = Appeal.objects.get()
    assert (appeal.user, appeal.job, appeal.text) == (blocked, None, "It was not spam.")
    assertContains(response, "You appealed on")
    assertContains(response, "A moderator will answer here.")
    assertNotContains(response, "Send appeal")


def test_empty_appeal_is_not_sent(client, blocked):
    """The text is required (D18).

    1. Log in as blocked Anna
    2. Send the form on /blocked/ empty
    3. Expect: the page again with "This field is required."; no appeal
    """
    log_in(client)

    response = client.post(reverse("blocked"), {"text": ""})

    assertContains(response, "This field is required.")
    assert not Appeal.objects.exists()


def test_second_appeal_of_the_same_block_is_not_saved(client, blocked):
    """One appeal per block, also from a second tab (D17).

    1. Log in as blocked Anna and send an appeal
    2. Send another one
    3. Expect: one appeal, the first
    """
    log_in(client)
    client.post(reverse("blocked"), {"text": "First"})

    client.post(reverse("blocked"), {"text": "Second"})

    assert list(Appeal.objects.values_list("text", flat=True)) == ["First"]


def test_blocked_user_reads_the_rejection(client, blocked, moderator):
    """After "Rejected" the user reads the answer at the next login (D18, D19).

    1. Blocked Anna's appeal is rejected with "The ads were spam."
    2. Log in as Anna
    3. Expect: /blocked/ reads "A moderator rejected the appeal:" and the answer
    """
    appeal = Appeal.objects.create(user=blocked, text="Not spam")
    appeal.decide(Appeal.Decision.REJECTED, "The ads were spam.", moderator)

    response = blocked_page(client)

    assertContains(response, "A moderator rejected the appeal:")
    assertContains(response, "The ads were spam.")


def test_accepted_appeal_lets_the_user_log_in(client, blocked, moderator):
    """After "Accepted" the user simply logs in (D19).

    1. Blocked Anna logs in, so the session has the mark
    2. Her appeal is accepted
    3. Expect: /blocked/ goes to the login page; a new login goes to "My jobs"
    """
    log_in(client)
    appeal = Appeal.objects.create(user=blocked, text="Not spam")
    appeal.decide(Appeal.Decision.ACCEPTED, "Sorry.", moderator)

    assertRedirects(client.get(reverse("blocked")), reverse("login"))
    assertRedirects(log_in(client), reverse("my_jobs"))


# The removed job's page (D21, D22, D26)


def test_employer_reads_the_reason_and_the_form(employer, removed_job):
    """Under the notice the employer reads the reason and can appeal (D22).

    1. Open Anna's removed job as Anna
    2. Expect: "Misleading" and "Send appeal"
    """
    response = Visitor(employer).get("job_detail", removed_job.pk)

    assertContains(response, "Misleading")
    assertContains(response, "Send appeal")


def test_worker_sees_the_notice_without_the_reason(removed_job):
    """A worker who applied sees the notice, not the reason or the form (D26).

    1. Ivan applied to Anna's job before it was removed
    2. Open the job as Ivan
    3. Expect: the notice, without "Misleading" and "Send appeal"
    """
    worker = make_worker("ivan@example.com")
    Application.objects.create(job=removed_job, worker=worker)

    response = Visitor(worker).get("job_detail", removed_job.pk)

    assertContains(response, "A moderator removed this job.")
    assertNotContains(response, "Misleading")
    assertNotContains(response, "Send appeal")


def test_employer_appeals_a_removed_job(employer, removed_job):
    """The appeal is saved with the job; the page says when (D22).

    1. As Anna, send "The ad is correct." on her removed job's page
    2. Expect: one appeal of Anna with the job; "Appeal sent." and "You appealed on",
       without "Send appeal"
    """
    response = Visitor(employer).post(
        "job_appeal",
        removed_job.pk,
        data={"text": "The ad is correct."},
        follow=True,
    )

    appeal = Appeal.objects.get()
    assert (appeal.user, appeal.job) == (employer, removed_job)
    assertContains(response, "Appeal sent.")
    assertContains(response, "You appealed on")
    assertNotContains(response, "Send appeal")


def test_empty_job_appeal_shows_the_error_on_the_job_page(employer, removed_job):
    """The text is required; the error is on the job's page (D18).

    1. As Anna, send the form on her removed job's page empty
    2. Expect: the job page with "This field is required."; no appeal
    """
    response = Visitor(employer).post("job_appeal", removed_job.pk, data={"text": ""})

    assertContains(response, "This field is required.")
    assertContains(response, "Misleading")
    assert not Appeal.objects.exists()


def test_second_job_appeal_is_not_saved(employer, removed_job):
    """One appeal per removal, also from a second tab (D22, D17).

    1. As Anna, send an appeal of her removed job, then another
    2. Expect: one appeal, the first
    """
    as_employer = Visitor(employer)
    as_employer.post("job_appeal", removed_job.pk, data={"text": "First"})

    as_employer.post("job_appeal", removed_job.pk, data={"text": "Second"})

    assert list(Appeal.objects.values_list("text", flat=True)) == ["First"]


def test_open_job_is_not_appealed(employer):
    """Only a removed job can be appealed.

    1. As Anna, send an appeal of her open job
    2. Expect: no appeal
    """
    job = make_job(employer)

    Visitor(employer).post("job_appeal", job.pk, data={"text": "Why?"})

    assert not Appeal.objects.exists()


def test_job_removed_by_the_block_has_no_form(employer, moderator):
    """A job removed by the block is appealed through the block (D21).

    1. Block Anna, then unblock her: her job stays removed with the block's reason
    2. As Anna, open the job, then send an appeal of it anyway
    3. Expect: "The employer's account was blocked" without "Send appeal"; no appeal
    """
    job = make_job(employer)
    employer.block(User.BlockReason.SPAM)
    employer.unblock()
    as_employer = Visitor(employer)

    page = as_employer.get("job_detail", job.pk)
    as_employer.post("job_appeal", job.pk, data={"text": "Why?"})

    assertContains(page, "The employer&#x27;s account was blocked")
    assertNotContains(page, "Send appeal")
    assert not Appeal.objects.exists()


def test_another_employer_cannot_appeal_the_job(removed_job):
    """Only the job's employer appeals it.

    1. As Karl, another employer, send an appeal of Anna's removed job
    2. Expect: 404; no appeal
    """
    karl = make_employer("karl@example.com")

    response = Visitor(karl).post("job_appeal", removed_job.pk, data={"text": "x"})

    assert response.status_code == 404
    assert not Appeal.objects.exists()


def test_worker_cannot_appeal_a_job(removed_job):
    """Workers do not appeal jobs.

    1. As Ivan, a worker, send an appeal of Anna's removed job
    2. Expect: 403; no appeal
    """
    worker = make_worker("ivan@example.com")

    response = Visitor(worker).post("job_appeal", removed_job.pk, data={"text": "x"})

    assert response.status_code == 403
    assert not Appeal.objects.exists()


# The header count (D23)


def test_moderator_sees_the_appeals_in_the_header(blocked, moderator):
    """Staff see "Appeals N" linking to the admin list while appeals wait (D23).

    1. Save two appeals of blocked Anna without a decision
    2. Open the job list as the moderator
    3. Expect: a link to the appeals' admin list with the count 2
    """
    Appeal.objects.create(user=blocked, text="First")
    Appeal.objects.create(user=blocked, text="Second")

    response = Visitor(moderator).get("home")

    assertContains(response, reverse("admin:accounts_appeal_changelist"))
    assertContains(response, '<span class="badge badge-warning badge-sm">2</span>')


def test_moderator_without_waiting_appeals_sees_no_link(blocked, moderator):
    """No appeals without a decision: no link (D23).

    1. Save a rejected appeal of blocked Anna
    2. Open the job list as the moderator
    3. Expect: no link to the appeals' admin list
    """
    appeal = Appeal.objects.create(user=blocked, text="First")
    appeal.decide(Appeal.Decision.REJECTED, "No.", moderator)

    response = Visitor(moderator).get("home")

    assertNotContains(response, reverse("admin:accounts_appeal_changelist"))


def test_employer_sees_no_appeals_link(blocked):
    """Only staff see the count (D23).

    1. Save an appeal of blocked Anna
    2. Open the job list as Karl, an employer
    3. Expect: no link to the appeals' admin list
    """
    Appeal.objects.create(user=blocked, text="First")

    response = Visitor(make_employer("karl@example.com")).get("home")

    assertNotContains(response, reverse("admin:accounts_appeal_changelist"))
