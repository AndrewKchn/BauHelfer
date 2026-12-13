"""Integration tests: the block reason, the employer and the search in the admin lists
(#45, iteration 4).

Spec: docs/specs/moderation.md (D27-D29). Django test client: the admin's user list with its
filter and the admin's job list with its search, with the database. The columns themselves
are in tests/unit/accounts/test_admin_lists.py and tests/unit/jobs/test_admin.py.
"""

import pytest
from pytest_django.asserts import assertContains, assertNotContains

from apps.accounts.models import User
from tests.support.factories import make_employer, make_job, make_worker
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(45)]


@pytest.fixture
def as_moderator():
    """An admin looking at the lists."""
    return Visitor(User.objects.create_superuser(email="mod@example.com", password="x"))


@pytest.fixture
def karl():
    """Karl, a worker blocked for fraud."""
    user = make_worker("karl@example.com")
    user.block(User.BlockReason.FRAUD)
    return user


@pytest.fixture
def ivan():
    """Ivan, a worker who is not blocked."""
    return make_worker("ivan@example.com")


# The user list (D27)


def test_user_list_shows_the_block_reason(as_moderator, karl, ivan):
    """The moderator sees who is blocked and why in the user list.

    1. Block Karl for fraud; Ivan is not blocked
    2. The moderator opens the user list
    3. Expect: a "Blocked" column; "Fraud" in Karl's row, "-" in Ivan's
    """
    response = as_moderator.get("admin:accounts_user_changelist")

    assertContains(response, "Blocked")
    assertContains(response, '<td class="field-blocked">Fraud</td>', html=True)
    assertContains(response, '<td class="field-blocked">-</td>', html=True)


def test_user_list_filters_by_the_block_reason(as_moderator, karl, ivan):
    """The filter by reason leaves only the users blocked for it.

    1. Block Karl for fraud; Ivan is not blocked
    2. The moderator filters the user list by "Fraud"
    3. Expect: Karl is listed, Ivan is not
    """
    response = as_moderator.get(
        "admin:accounts_user_changelist", data={"blocked_reason__exact": "fraud"}
    )

    assertContains(response, "karl@example.com")
    assertNotContains(response, "ivan@example.com")


def test_user_list_filter_offers_the_reasons(as_moderator):
    """The filter lists every block reason.

    1. The moderator opens the user list
    2. Expect: a "By block reason" filter with a link for each reason
    """
    response = as_moderator.get("admin:accounts_user_changelist")

    assertContains(response, "By block reason")
    for value, label in User.BlockReason.choices:
        assertContains(response, f'href="?blocked_reason__exact={value}"')
        assertContains(response, label)


# The job list (D28)


def test_job_list_shows_the_employer(as_moderator):
    """The moderator sees who posted each job.

    1. Anna and Bernd post a job each
    2. The moderator opens the job list
    3. Expect: each row has its employer's email
    """
    make_job(make_employer("anna@example.com"))
    make_job(make_employer("bernd@example.com"))

    response = as_moderator.get("admin:jobs_job_changelist")

    assertContains(
        response, '<td class="field-employer nowrap">anna@example.com</td>', html=True
    )
    assertContains(
        response, '<td class="field-employer nowrap">bernd@example.com</td>', html=True
    )


def test_job_list_loads_the_employers_with_the_jobs(as_moderator):
    """More jobs of more employers cost no more queries (D28).

    1. One employer posts one job; count the job list's queries
    2. Three more employers post a job each; count again
    3. Expect: the same number of queries
    """
    make_job(make_employer("anna@example.com"))
    with_one = as_moderator.count_queries("admin:jobs_job_changelist")
    for email in ("bernd@example.com", "clara@example.com", "dora@example.com"):
        make_job(make_employer(email))

    with_four = as_moderator.count_queries("admin:jobs_job_changelist")

    assert with_four == with_one


# The search in the job list (D29)


@pytest.fixture
def two_jobs():
    """Anna's job on Lindwurmstraße and Bernd's job on Tal."""
    make_job(make_employer("anna@example.com"), address="Lindwurmstraße 1")
    make_job(make_employer("bernd@example.com"), address="Tal 5")


def test_job_list_is_searched_by_the_employers_email(as_moderator, two_jobs):
    """A moderator finds an employer's jobs by part of their email.

    1. Anna and Bernd post a job each
    2. The moderator searches the job list for "anna"
    3. Expect: Anna's job is listed, Bernd's is not
    """
    response = as_moderator.get("admin:jobs_job_changelist", data={"q": "anna"})

    assertContains(response, "anna@example.com")
    assertNotContains(response, "bernd@example.com")


def test_job_list_is_searched_by_the_address(as_moderator, two_jobs):
    """A moderator finds the jobs at an address by part of it.

    1. Anna posts a job on Lindwurmstraße, Bernd on Tal
    2. The moderator searches the job list for "lindwurm"
    3. Expect: Anna's job is listed, Bernd's is not
    """
    response = as_moderator.get("admin:jobs_job_changelist", data={"q": "lindwurm"})

    assertContains(response, "anna@example.com")
    assertNotContains(response, "bernd@example.com")
