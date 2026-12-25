"""Unit tests: a job's removal reason and appeals, the model and the admin (#45, iteration 3).

Spec: docs/specs/moderation.md (D17, D19-D24). Part 1 of the iteration: the pages
(/blocked/, the form on the job page, the header count) come in part 2.
"""

import datetime

import pytest
from django.contrib import admin
from django.contrib.admin.utils import flatten_fieldsets
from django.core.exceptions import ValidationError
from django.test import RequestFactory
from django.utils import timezone, translation

from apps.accounts.admin import UserAdmin
from apps.accounts.models import Appeal, User
from apps.jobs.admin import JobAdmin
from apps.jobs.models import Application, Job
from tests.support.factories import make_employer, make_job, make_worker

pytestmark = [pytest.mark.django_db, pytest.mark.story(45)]


@pytest.fixture
def employer():
    """Anna, an employer."""
    return make_employer("anna@example.com")


@pytest.fixture
def job(employer):
    """Anna's open job for 2 workers."""
    return make_job(employer, workers_needed=2)


@pytest.fixture
def moderator():
    """An admin who decides appeals."""
    return User.objects.create_superuser("mod@example.com", "x")


def accept(job, email, workers=1):
    """Save an accepted application of a new worker with `workers` people to `job`."""
    return Application.objects.create(
        job=job,
        worker=make_worker(email),
        status="accepted",
        workers_offered=workers,
        workers_accepted=workers,
    )


def admin_request(moderator):
    """A request to the admin made by `moderator`."""
    request = RequestFactory().post("/")
    request.user = moderator
    return request


# The job's removal reason (D20, D21, D24)


def test_job_removal_reasons():
    """The reasons a moderator removes a job for (D21).

    1. Read the choices of Job.RemovalReason
    2. Expect: illegal work, fraud, spam, misleading, other, and the one a block sets
    """
    assert [value for value, _ in Job.RemovalReason.choices] == [
        "illegal_work",
        "fraud",
        "spam",
        "misleading",
        "other",
        "account_blocked",
    ]
    assert (
        Job.RemovalReason.ACCOUNT_BLOCKED.label == "The employer's account was blocked"
    )


def test_remove_sets_the_status_the_time_and_the_reason(job):
    """remove() hides the job and says when and why (D20, D24).

    1. Remove Anna's job for illegal work
    2. Expect: status "removed", removed_at set, reason "illegal_work"
    """
    job.remove(Job.RemovalReason.ILLEGAL_WORK)

    job.refresh_from_db()
    assert job.status == Job.Status.REMOVED
    assert job.removed_at is not None
    assert job.removed_reason == "illegal_work"


def test_restore_opens_a_job_with_places_left(job):
    """A job with places left comes back open, without its reason (D22).

    1. Accept 1 worker for Anna's job for 2; remove the job
    2. Restore it
    3. Expect: status "open", no removed_at, no reason; the application still accepted
    """
    application = accept(job, "ivan@example.com")
    job.remove(Job.RemovalReason.SPAM)

    job.restore()

    job.refresh_from_db()
    application.refresh_from_db()
    assert job.status == Job.Status.OPEN
    assert job.removed_at is None
    assert job.removed_reason == ""
    assert application.status == Application.Status.ACCEPTED


def test_restore_fills_a_job_with_all_its_workers(job):
    """A job that had all its workers comes back filled (D22).

    1. Accept a crew of 2 for Anna's job for 2; remove the job
    2. Restore it
    3. Expect: status "filled"
    """
    accept(job, "ivan@example.com", workers=2)
    job.remove(Job.RemovalReason.FRAUD)

    job.restore()

    job.refresh_from_db()
    assert job.status == Job.Status.FILLED


def test_block_gives_the_jobs_the_block_reason(employer, job):
    """Jobs removed by a block say so (D21).

    1. Block Anna
    2. Expect: her job "removed", reason "account_blocked", removed_at set
    """
    employer.block(User.BlockReason.FRAUD)

    job.refresh_from_db()
    assert job.status == Job.Status.REMOVED
    assert job.removed_reason == "account_blocked"
    assert job.removed_at is not None


# The job's admin page (D20)


def save_job_in_admin(moderator, job, reason):
    """Save `job`'s admin page with `reason`, as a moderator does (D20)."""
    model_admin = JobAdmin(Job, admin.site)
    old_reason = job.removed_reason
    job.removed_reason = reason
    form = model_admin.get_form(admin_request(moderator), job)(instance=job)
    form.changed_data = ["removed_reason"] if reason != old_reason else []
    model_admin.save_model(admin_request(moderator), job, form, change=True)
    job.refresh_from_db()


def test_choosing_a_reason_on_the_job_page_removes_it(moderator, job):
    """A reason on the job's admin page removes the job (D20).

    1. Save Anna's job page with the reason "misleading"
    2. Expect: status "removed", removed_at set
    """
    save_job_in_admin(moderator, job, "misleading")

    assert job.status == Job.Status.REMOVED
    assert job.removed_at is not None


def test_clearing_the_reason_on_the_job_page_restores_it(moderator, job):
    """An empty reason brings the job back, as an empty block reason unblocks (D20, D22).

    1. Remove Anna's job
    2. Save its page with an empty reason
    3. Expect: status "open"
    """
    job.remove(Job.RemovalReason.SPAM)

    save_job_in_admin(moderator, job, "")

    assert job.status == Job.Status.OPEN


def test_saving_the_job_page_again_keeps_the_removal_time(moderator, job):
    """Saving with the same reason does not move removed_at (D20, D24).

    1. Remove Anna's job and remember removed_at
    2. Save its page with the same reason
    3. Expect: removed_at unchanged
    """
    job.remove(Job.RemovalReason.SPAM)
    job.refresh_from_db()
    removed_at = job.removed_at

    save_job_in_admin(moderator, job, "spam")

    assert job.removed_at == removed_at


def test_job_admin_shows_the_reason_and_the_time(moderator, job):
    """The job's admin page has the reason; the time is read-only (D20, D24).

    1. Ask the fields and the read-only fields of Anna's job page
    2. Expect: removed_reason and removed_at among the fields, removed_at read-only
    """
    model_admin = JobAdmin(Job, admin.site)
    request = admin_request(moderator)

    fields = model_admin.get_fields(request, job)

    assert {"removed_reason", "removed_at"} <= set(fields)
    assert "removed_at" in model_admin.get_readonly_fields(request, job)


# One appeal per block, one per removal (D17, D22, D24)


def test_appeal_text_is_at_most_2000_characters(employer):
    """The appeal's text is required and at most 2000 characters (D18).

    1. Check an appeal with 2001 characters and one with an empty text
    2. Expect: both refused
    """
    employer.block(User.BlockReason.SPAM)

    with pytest.raises(ValidationError):
        Appeal(user=employer, text="x" * 2001).full_clean()
    with pytest.raises(ValidationError):
        Appeal(user=employer, text="").full_clean()


def test_user_not_blocked_cannot_appeal(employer):
    """Nothing to appeal without a block (D17).

    1. Ask can_appeal() of Anna, not blocked
    2. Expect: False
    """
    assert employer.can_appeal() is False


def test_blocked_user_can_appeal_once(employer):
    """A blocked user appeals once per block (D17).

    1. Block Anna: she can appeal
    2. She appeals
    3. Expect: block_appeal() is that appeal; can_appeal() False
    """
    employer.block(User.BlockReason.SPAM)
    assert employer.can_appeal() is True

    appeal = Appeal.objects.create(user=employer, text="It was a mistake.")

    assert employer.block_appeal() == appeal
    assert employer.can_appeal() is False


@pytest.mark.story(179)
def test_an_unblocked_user_has_no_block_appeal(employer, moderator):
    """After an accepted appeal the user is not blocked, so no appeal is current (D17).

    1. Block Anna; she appeals; the moderator accepts: she is unblocked
    2. Ask block_appeal()
    3. Expect: None, although her old appeal is still saved
    """
    employer.block(User.BlockReason.SPAM)
    appeal = Appeal.objects.create(user=employer, text="It was a mistake.")
    appeal.decide(Appeal.Decision.ACCEPTED, "Sorry.", moderator)
    employer.refresh_from_db()

    assert employer.block_appeal() is None
    assert employer.appeals.exists()


def test_a_new_block_allows_a_new_appeal(employer):
    """An appeal of an earlier block does not count for a new one (D17).

    1. Anna appealed yesterday; today she is blocked again
    2. Expect: can_appeal() True, block_appeal() None
    """
    yesterday = timezone.now() - datetime.timedelta(days=1)
    appeal = Appeal.objects.create(user=employer, text="First time.")
    Appeal.objects.filter(pk=appeal.pk).update(sent_at=yesterday)

    employer.block(User.BlockReason.SPAM)

    assert employer.can_appeal() is True
    assert employer.block_appeal() is None


def test_an_appeal_of_a_job_is_not_an_appeal_of_the_block(employer, job):
    """A job's appeal and the block's appeal are counted apart (D24).

    1. Anna's job is removed; she is blocked; after the block her job's appeal is saved
    2. Expect: she can still appeal the block
    """
    job.remove(Job.RemovalReason.SPAM)
    employer.block(User.BlockReason.FRAUD)

    Appeal.objects.create(user=employer, job=job, text="The ad is fine.")

    assert employer.can_appeal() is True


def test_removed_job_can_be_appealed_once(employer, job):
    """The employer appeals a removed job once per removal (D22).

    1. Remove Anna's job: it can be appealed
    2. She appeals
    3. Expect: removal_appeal() is that appeal; can_appeal() False
    """
    job.remove(Job.RemovalReason.MISLEADING)
    assert job.can_appeal() is True

    appeal = Appeal.objects.create(user=employer, job=job, text="The ad is true.")

    assert job.removal_appeal() == appeal
    assert job.can_appeal() is False


def test_a_new_removal_allows_a_new_appeal(employer, job):
    """An appeal of an earlier removal does not count for a new one (D22).

    1. Anna appealed her job's removal yesterday; the job came back; today it is removed again
    2. Expect: can_appeal() True, removal_appeal() None
    """
    yesterday = timezone.now() - datetime.timedelta(days=1)
    appeal = Appeal.objects.create(user=employer, job=job, text="First time.")
    Appeal.objects.filter(pk=appeal.pk).update(sent_at=yesterday)

    job.remove(Job.RemovalReason.SPAM)

    assert job.can_appeal() is True
    assert job.removal_appeal() is None


def test_open_job_cannot_be_appealed(job):
    """Nothing to appeal on a job that is not removed (D22).

    1. Ask can_appeal() of an open job
    2. Expect: False
    """
    assert job.can_appeal() is False


def test_job_removed_by_a_block_is_not_appealed_alone(employer, job):
    """A job removed by the block is appealed through the block (D21).

    1. Block Anna
    2. Expect: her job's can_appeal() False
    """
    employer.block(User.BlockReason.FRAUD)
    job.refresh_from_db()

    assert job.can_appeal() is False


# The decision (D19, D22)


def test_accepting_a_block_appeal_unblocks(employer, moderator):
    """ "Accepted" unblocks and records who decided, when and the answer (D19).

    1. Block Anna; she appeals
    2. The moderator accepts it with an answer
    3. Expect: Anna not blocked; the appeal accepted, with the answer, the moderator, the time
    """
    employer.block(User.BlockReason.FRAUD)
    appeal = Appeal.objects.create(user=employer, text="The client did not pay me.")

    appeal.decide(Appeal.Decision.ACCEPTED, "You are right, sorry.", moderator)

    employer.refresh_from_db()
    appeal.refresh_from_db()
    assert employer.is_blocked is False
    assert appeal.decision == "accepted"
    assert appeal.answer == "You are right, sorry."
    assert appeal.decided_by == moderator
    assert appeal.decided_at is not None


def test_rejecting_a_block_appeal_keeps_the_block(employer, moderator):
    """ "Rejected" leaves the block (D19).

    1. Block Anna; she appeals
    2. The moderator rejects it
    3. Expect: Anna still blocked; the appeal rejected
    """
    employer.block(User.BlockReason.FRAUD)
    appeal = Appeal.objects.create(user=employer, text="Not me.")

    appeal.decide(Appeal.Decision.REJECTED, "Three reports.", moderator)

    employer.refresh_from_db()
    assert employer.is_blocked is True
    assert appeal.decision == "rejected"


def test_accepting_a_job_appeal_brings_the_job_back(employer, job, moderator):
    """ "Accepted" on a job's appeal restores the job, not the account (D22).

    1. Remove Anna's job; she appeals it
    2. The moderator accepts
    3. Expect: the job open again
    """
    job.remove(Job.RemovalReason.MISLEADING)
    appeal = Appeal.objects.create(user=employer, job=job, text="The ad is true.")

    appeal.decide(Appeal.Decision.ACCEPTED, "Checked, fine.", moderator)

    job.refresh_from_db()
    assert job.status == Job.Status.OPEN


def test_rejecting_a_job_appeal_keeps_it_removed(employer, job, moderator):
    """ "Rejected" on a job's appeal leaves the job removed (D22).

    1. Remove Anna's job; she appeals it
    2. The moderator rejects
    3. Expect: the job still removed
    """
    job.remove(Job.RemovalReason.MISLEADING)
    appeal = Appeal.objects.create(user=employer, job=job, text="The ad is true.")

    appeal.decide(Appeal.Decision.REJECTED, "The rate is below minimum.", moderator)

    job.refresh_from_db()
    assert job.status == Job.Status.REMOVED


# The appeals' admin (D19, D23)


def appeal_admin():
    """The registered admin of Appeal."""
    return admin.site.get_model_admin(Appeal)


def test_appeals_without_a_decision_come_first(employer, moderator):
    """The moderators' list starts with the appeals still waiting (D23).

    1. Save an accepted appeal, then a waiting one
    2. Ask the admin list's queryset
    3. Expect: the waiting one first
    """
    employer.block(User.BlockReason.SPAM)
    decided = Appeal.objects.create(user=employer, text="First.")
    decided.decide(Appeal.Decision.REJECTED, "No.", moderator)
    employer.block(User.BlockReason.SPAM)
    waiting = Appeal.objects.create(user=employer, text="Second.")

    request = admin_request(moderator)
    appeals = list(
        appeal_admin().get_queryset(request).order_by(*appeal_admin().ordering)
    )

    assert appeals == [waiting, decided]


def test_moderators_do_not_add_appeals(moderator):
    """Only users send appeals; the admin has no "Add" (D23).

    1. Ask the Appeal admin whether the moderator may add one
    2. Expect: False
    """
    assert appeal_admin().has_add_permission(admin_request(moderator)) is False


def test_moderators_do_not_edit_the_users_text(employer, moderator):
    """The user's words and who sent them are read-only (D23).

    1. Ask the read-only fields of an appeal's page
    2. Expect: user, job, text and sent_at among them
    """
    employer.block(User.BlockReason.SPAM)
    appeal = Appeal.objects.create(user=employer, text="Mistake.")

    readonly = appeal_admin().get_readonly_fields(admin_request(moderator), appeal)

    assert {"user", "job", "text", "sent_at"} <= set(readonly)


def test_decided_appeal_cannot_be_decided_again(employer, moderator):
    """Once decided, the decision and the answer are read-only (D17, D19).

    1. Block Anna; her appeal is rejected
    2. Ask the read-only fields of its page
    3. Expect: decision and answer among them
    """
    employer.block(User.BlockReason.SPAM)
    appeal = Appeal.objects.create(user=employer, text="Mistake.")
    appeal.decide(Appeal.Decision.REJECTED, "No.", moderator)

    readonly = appeal_admin().get_readonly_fields(admin_request(moderator), appeal)

    assert {"decision", "answer"} <= set(readonly)


def test_choosing_a_decision_in_admin_decides(employer, moderator):
    """Saving the appeal's page with a decision runs decide() as this moderator (D19).

    1. Block Anna; she appeals
    2. The moderator saves the appeal's page with "accepted" and an answer
    3. Expect: Anna unblocked; the appeal decided by this moderator
    """
    employer.block(User.BlockReason.SPAM)
    appeal = Appeal.objects.create(user=employer, text="Mistake.")
    appeal.decision = Appeal.Decision.ACCEPTED
    appeal.answer = "Sorry."
    request = admin_request(moderator)
    form = appeal_admin().get_form(request, appeal)(instance=appeal)
    form.changed_data = ["decision", "answer"]

    appeal_admin().save_model(request, appeal, form, change=True)

    employer.refresh_from_db()
    appeal.refresh_from_db()
    assert employer.is_blocked is False
    assert appeal.decided_by == moderator


@pytest.mark.parametrize("role", ["employer", "worker", ""])
def test_user_admin_page_lists_the_appeals(moderator, role):
    """Every user's admin page lists their appeals, whatever the role (D23).

    1. Ask the inlines of a user's admin page
    2. Expect: the appeals' inline among them
    """
    user = User.objects.create_user(f"{role or 'none'}@example.com", "x", role=role)

    inlines = UserAdmin(User, admin.site).get_inlines(admin_request(moderator), user)

    assert any(inline.model is Appeal for inline in inlines)


def test_job_admin_page_lists_the_appeals(moderator, job):
    """The job's admin page lists its appeals (D23).

    1. Ask the inlines of Anna's job page
    2. Expect: the appeals' inline among them
    """
    inlines = JobAdmin(Job, admin.site).get_inlines(admin_request(moderator), job)

    assert any(inline.model is Appeal for inline in inlines)


def test_admin_fields_of_the_appeal_page(employer, moderator):
    """The appeal's page shows the decision and the answer to fill (D19).

    1. Ask the fields of a waiting appeal's page
    2. Expect: decision and answer among them, not read-only
    """
    employer.block(User.BlockReason.SPAM)
    appeal = Appeal.objects.create(user=employer, text="Mistake.")
    request = admin_request(moderator)

    fields = flatten_fieldsets(appeal_admin().get_fieldsets(request, appeal))
    readonly = appeal_admin().get_readonly_fields(request, appeal)

    assert {"decision", "answer"} <= set(fields)
    assert not {"decision", "answer"} & set(readonly)


def test_decision_has_the_appeals_gender_in_russian():
    """An appeal is "принято", an application "принята": each has its own word (D31).

    1. Switch to Russian
    2. Read the "accepted" label of an appeal's decision and of an application's status
    3. Expect: "Принято" for the appeal (neuter), "Принята" for the application (feminine)
    """
    with translation.override("ru"):
        assert str(Appeal.Decision.ACCEPTED.label) == "Принято"
        assert str(Appeal.Decision.REJECTED.label) == "Отклонено"
        assert str(Application.Status.ACCEPTED.label) == "Принята"


@pytest.mark.story(179)
def test_saving_an_appeal_without_a_decision_keeps_it_waiting(employer, moderator):
    """Saving the appeal's page with only an answer saves it, and decides nothing (D19).

    1. Block Anna; she appeals
    2. The moderator saves the appeal's page with an answer and no decision
    3. Expect: the answer saved; no decision, nobody decided it; Anna still blocked
    """
    employer.block(User.BlockReason.SPAM)
    appeal = Appeal.objects.create(user=employer, text="Mistake.")
    appeal.answer = "Looking into it."
    request = admin_request(moderator)
    form = appeal_admin().get_form(request, appeal)(instance=appeal)
    form.changed_data = ["answer"]

    appeal_admin().save_model(request, appeal, form, change=True)

    appeal.refresh_from_db()
    employer.refresh_from_db()
    assert appeal.answer == "Looking into it."
    assert appeal.decision == ""
    assert appeal.decided_by is None
    assert employer.is_blocked is True
