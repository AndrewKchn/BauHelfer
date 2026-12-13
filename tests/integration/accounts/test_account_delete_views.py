"""Integration tests: deleting one's account through the Django test client (#44).

Spec: docs/specs/account-deletion.md, iteration 2 (D1, D4-D7, D10, D11). The password form
and the jobs in the way are unit-tested in tests/unit/accounts/test_deletion.py; here the
page: who gets it, what a POST deletes, what blocks it, where the user lands.
"""

import datetime

import pytest
from django.contrib.auth import get_user_model
from django.core.files.storage import default_storage
from django.urls import reverse
from django.utils import timezone
from pytest_django.asserts import assertContains, assertNotContains, assertRedirects

from apps.chat.models import Message
from apps.jobs.models import Application, Job
from tests.support.factories import make_employer, make_job, make_worker
from tests.support.photos import add_photos
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(44)]

User = get_user_model()
DAY = datetime.timedelta(days=1)


@pytest.fixture
def employer():
    """Anna, an employer; her password is "x" (factories.py)."""
    return make_employer("anna@example.com")


@pytest.fixture
def worker():
    """Ivan, a worker; his password is "x"."""
    return make_worker("ivan@example.com")


def accepted(job, worker):
    """An accepted application of `worker` to `job`."""
    return Application.objects.create(
        job=job, worker=worker, workers_accepted=1, status=Application.Status.ACCEPTED
    )


def past_job(employer):
    """A job of `employer` two days ago: over, so it blocks nothing (D6)."""
    return make_job(employer, date=timezone.localdate() - 2 * DAY)


def future_job(employer):
    """A job of `employer` next week."""
    return make_job(employer, date=timezone.localdate() + 7 * DAY)


# Who gets the page (D8, D11)


def test_guest_is_sent_to_login():
    """Deleting is only for a logged-in user (D8).

    1. A guest opens /accounts/delete/
    2. Expect: a redirect to the login page, back to the deletion after it
    """
    url = reverse("account_delete")

    response = Visitor().get("account_delete")

    assertRedirects(response, f"{reverse('login')}?next={url}")


def test_user_without_role_reaches_both_pages():
    """A user who never chose a role can still export and delete (D11).

    1. A user without a role opens /accounts/export/ and /accounts/delete/
    2. Expect: 200 for both, not the redirect to the role choice
    """
    user = make_worker("new@example.com", profile=False)
    user.role = ""
    user.save()
    visitor = Visitor(user)

    assert visitor.get("data_export").status_code == 200
    assert visitor.get("account_delete").status_code == 200


@pytest.mark.parametrize(
    ("role", "page"),
    [("worker", "worker_profile"), ("employer", "employer_profile")],
)
def test_profile_page_links_to_the_deletion(role, page):
    """The worker's and the employer's own profile page offer "Delete account" (D7).

    1. A worker / an employer opens their profile page
    2. Expect: a red link "Delete account" to /accounts/delete/
    """
    user = make_worker() if role == "worker" else make_employer("anna@example.com")

    response = Visitor(user).get(page)

    assertContains(
        response,
        f'<a href="{reverse("account_delete")}" class="btn btn-error w-full sm:w-auto">'
        "Delete account</a>",
        html=True,
    )


# The page (D4, D5)


def test_page_offers_the_export_and_asks_for_the_password(worker):
    """What goes, the export first, then the password (D4, D5).

    1. Ivan opens /accounts/delete/
    2. Expect: the warning, a link to the export, a password field, the red button
    """
    response = Visitor(worker).get("account_delete")

    assertContains(response, "It cannot be undone.")
    assertContains(response, f'href="{reverse("data_export")}"')
    assertContains(response, 'type="password"')
    assertContains(response, "Delete my account")


def test_wrong_password_deletes_nothing(worker):
    """A wrong password keeps the account and says so (D4).

    1. Ivan sends the form with a wrong password
    2. Expect: the page again with "Wrong password."; Ivan still exists
    """
    response = Visitor(worker).post("account_delete", data={"password": "guess"})

    assertContains(response, "Wrong password.")
    assert User.objects.filter(pk=worker.pk).exists()


# Deleting (D1, D10)


def test_right_password_deletes_and_logs_out(worker):
    """The account is gone, the user logged out, home with a message (D10).

    1. Ivan sends the form with his password, following the redirect
    2. Expect: home page with "Your account has been deleted."; Ivan no longer exists;
       the session no longer names him; his profile page now sends to the login
    """
    visitor = Visitor(worker)

    response = visitor.post("account_delete", data={"password": "x"}, follow=True)

    assertRedirects(response, reverse("home"))
    assertContains(response, "Your account has been deleted.")
    assert not User.objects.filter(pk=worker.pk).exists()
    assert "_auth_user_id" not in visitor.client.session
    profile = reverse("worker_profile")
    assertRedirects(visitor.get("worker_profile"), f"{reverse('login')}?next={profile}")


def test_deleting_a_worker_deletes_their_applications_and_chats(employer, worker):
    """CASCADE takes the worker's applications and chats; the employer's job stays (D1).

    1. Ivan worked on Anna's past job and wrote in its chat
    2. Ivan deletes his account
    3. Expect: no application and no message left; Anna's job still exists
    """
    job = past_job(employer)
    application = accepted(job, worker)
    Message.objects.create(application=application, sender=worker, text="Hello.")

    Visitor(worker).post("account_delete", data={"password": "x"})

    assert not Application.objects.exists()
    assert not Message.objects.exists()
    assert Job.objects.filter(pk=job.pk).exists()


def test_deleting_an_employer_deletes_photo_files(
    employer, django_capture_on_commit_callbacks
):
    """The page deletes the files of the employer's job photos too (D1; a "Done when" item of #44).

    1. Anna's past job has two photos; remember their file names
    2. Anna deletes her account; the after-commit callbacks run
    3. Expect: her job and both files are gone
    """
    names = [photo.image.name for photo in add_photos(past_job(employer), 2)]

    with django_capture_on_commit_callbacks(execute=True):
        Visitor(employer).post("account_delete", data={"password": "x"})

    assert not Job.objects.exists()
    assert not any(default_storage.exists(name) for name in names)


# Jobs in the way (D6)


def test_worker_with_a_job_ahead_gets_the_list_not_the_form(employer, worker):
    """An accepted job ahead: "withdraw first" and a link to My applications (D6).

    1. Ivan is accepted for Anna's job next week; he opens /accounts/delete/
    2. Expect: "First withdraw from these jobs", the job in the list linking to My
       applications (not the menu's link); no password field
    """
    accepted(future_job(employer), worker)

    response = Visitor(worker).get("account_delete")

    assertContains(response, "First withdraw from these jobs")
    assertContains(response, f'class="link" href="{reverse("my_applications")}"')
    assertNotContains(response, 'type="password"')


def test_employer_with_a_job_ahead_gets_links_to_the_jobs(employer, worker):
    """An employer's accepted job ahead: "cancel first" and a link to the job (D6).

    1. Ivan is accepted for Anna's job next week; she opens /accounts/delete/
    2. Expect: "First cancel these jobs", a link to the job's page; no password field
    """
    job = future_job(employer)
    accepted(job, worker)

    response = Visitor(employer).get("account_delete")

    assertContains(response, "First cancel these jobs")
    assertContains(
        response, f'class="link" href="{reverse("job_detail", args=[job.pk])}"'
    )
    assertNotContains(response, 'type="password"')


def test_post_with_a_job_ahead_deletes_nothing(employer, worker):
    """A POST sent anyway, with the right password, still deletes nothing (D6).

    1. Ivan is accepted for Anna's job next week
    2. Ivan sends the form with his password by hand
    3. Expect: the list of jobs again; Ivan and his application still exist
    """
    accepted(future_job(employer), worker)

    response = Visitor(worker).post("account_delete", data={"password": "x"})

    assertContains(response, "First withdraw from these jobs")
    assert User.objects.filter(pk=worker.pk).exists()
    assert Application.objects.filter(worker=worker).exists()
