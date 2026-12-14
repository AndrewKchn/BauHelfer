"""Unit tests: who is blocked, in the admin's user list (#45, iteration 4).

Spec: docs/specs/moderation.md (D27). The list page itself is in
tests/integration/accounts/test_admin_lists.py.
"""

import pytest
from django.contrib import admin

from apps.accounts.models import User

pytestmark = [pytest.mark.story(45)]


def user_admin():
    """The admin class of User, as /admin/ uses it."""
    return admin.site.get_model_admin(User)


def test_user_list_has_a_blocked_column():
    """The user list has a "Blocked" column right after the email.

    1. Read list_display of the User admin
    2. Expect: "blocked" comes second, after "email"
    """
    assert user_admin().list_display[:2] == ("email", "blocked")


def test_blocked_column_shows_the_reason():
    """A blocked user's row shows why they were blocked.

    1. Make a user blocked for fraud (not saved)
    2. Ask the admin's "blocked" column for its value
    3. Expect: "Fraud", the reason's label
    """
    user = User(email="karl@example.com", blocked_reason=User.BlockReason.FRAUD)

    assert user_admin().blocked(user) == "Fraud"


def test_blocked_column_is_empty_for_a_user_not_blocked():
    """A user who is not blocked gets an empty value, which the list shows as "-".

    1. Make a user without a block reason (not saved)
    2. Ask the admin's "blocked" column for its value
    3. Expect: "" (Django shows it as "-")
    """
    user = User(email="ivan@example.com")

    assert user_admin().blocked(user) == ""


def test_blocked_column_title_and_sorting():
    """The column is titled "Blocked" and sorts by the reason.

    1. Read the "blocked" column's description and ordering
    2. Expect: "Blocked", ordered by blocked_reason
    """
    column = user_admin().blocked

    assert column.short_description == "Blocked"
    assert column.admin_order_field == "blocked_reason"


def test_user_list_filters_by_the_block_reason():
    """The user list can be filtered by the block reason.

    1. Read list_filter of the User admin
    2. Expect: blocked_reason comes after the filters it had
    """
    assert user_admin().list_filter == (
        "role",
        "preferred_language",
        "is_staff",
        "is_active",
        "blocked_reason",
    )
