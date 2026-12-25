"""Integration tests: the login, password reset and "Send the link again" pages refuse
too many tries (#91).

Each test goes through the whole stack: middleware, URL, view, form, template and cache.
Spec: docs/specs/rate-limits.md, iteration 1 (R5, R6, R8). The counters themselves are
unit-tested in tests/unit/accounts/test_rate_limits.py.
"""

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from pytest_django.asserts import assertContains, assertRedirects

pytestmark = [pytest.mark.django_db, pytest.mark.story(91)]

User = get_user_model()

PASSWORD = "Gerüst-2026-Munich"
IP = {"HTTP_X_FORWARDED_FOR": "203.0.113.7"}  # as Render's proxy passes it on
LOGIN_BLOCKED = "Too many failed login attempts. Please try again in 15 minutes or reset your password."
TOO_MANY_REQUESTS = "Too many requests. Please try again in 15 minutes."


@pytest.fixture
def anna():
    """A confirmed worker who can log in and reset her password."""
    return User.objects.create_user(
        email="anna@example.com",
        password=PASSWORD,
        role=User.Role.WORKER,
        email_verified_at=timezone.now(),
    )


def log_in(client, email="anna@example.com", password="wrong"):
    """Send the login form from the visitor's IP."""
    return client.post(
        reverse("login"), {"username": email, "password": password}, **IP
    )


def is_logged_in(client):
    """True if the test client's session belongs to a logged-in user."""
    return "_auth_user_id" in client.session


def test_login_page_refuses_the_right_password_after_five_failures(client, anna):
    """After 5 wrong passwords the login page shows the block, even for the right one (R5).

    1. Log in as Anna five times with a wrong password
    2. Log in with her right password
    3. Expect: the login page again with the block message; Anna is not logged in
    """
    for _ in range(5):
        log_in(client)

    response = log_in(client, password=PASSWORD)

    assertContains(response, LOGIN_BLOCKED)
    assert not is_logged_in(client)


def test_login_page_lets_in_after_four_failures(client, anna):
    """Four wrong passwords, then the right one: Anna lands on her page (R2, R6).

    1. Log in as Anna four times with a wrong password, then with the right one
    2. Expect: a redirect to "My applications"; Anna is logged in
    """
    for _ in range(4):
        log_in(client)

    response = log_in(client, password=PASSWORD)

    assertRedirects(response, reverse("my_applications"), fetch_redirect_response=False)
    assert is_logged_in(client)


def test_password_reset_sends_at_most_five_emails(client, anna, mailoutbox):
    """The 6th reset request for one address shows the message and sends nothing (R8).

    1. Ask for a reset link for Anna five times
    2. Expect: five redirects to "Check your email", five emails
    3. Ask a sixth time
    4. Expect: the form again with "Too many requests…"; still five emails
    """
    for _ in range(5):
        response = client.post(
            reverse("password_reset"), {"email": "anna@example.com"}, **IP
        )
        assertRedirects(response, reverse("password_reset_done"))

    response = client.post(
        reverse("password_reset"), {"email": "anna@example.com"}, **IP
    )

    assertContains(response, TOO_MANY_REQUESTS)
    assert len(mailoutbox) == 5


def test_password_reset_limit_does_not_tell_which_addresses_exist(client):
    """An address without an account reads the same message (R8, R3).

    1. Ask for a reset link for nobody@example.com six times
    2. Expect: the sixth answer is the form with "Too many requests…"
    """
    for _ in range(5):
        client.post(reverse("password_reset"), {"email": "nobody@example.com"}, **IP)

    response = client.post(
        reverse("password_reset"), {"email": "nobody@example.com"}, **IP
    )

    assertContains(response, TOO_MANY_REQUESTS)


def test_resend_page_is_limited_the_same_way(client):
    """ "Send the link again" refuses the 6th request for one address (R8, D8).

    1. Send the resend form for ben@example.com five times
    2. Expect: five redirects to the "sent" page
    3. Send it a sixth time
    4. Expect: the form again with "Too many requests…"
    """
    for _ in range(5):
        response = client.post(
            reverse("verify_email_resend"), {"email": "ben@example.com"}, **IP
        )
        assertRedirects(response, reverse("verify_email_resend_done"))

    response = client.post(
        reverse("verify_email_resend"), {"email": "ben@example.com"}, **IP
    )

    assertContains(response, TOO_MANY_REQUESTS)


def test_reset_and_resend_share_one_count_per_address(client, anna, mailoutbox):
    """Both pages send to the same inbox, so they share its 5 (R8, D8).

    1. Ask for a reset link for Anna three times, then twice for a new confirmation link
    2. Ask for a reset link once more
    3. Expect: "Too many requests…"; only the three reset emails went out
    """
    for _ in range(3):
        client.post(reverse("password_reset"), {"email": "anna@example.com"}, **IP)
    for _ in range(2):
        client.post(reverse("verify_email_resend"), {"email": "anna@example.com"}, **IP)

    response = client.post(
        reverse("password_reset"), {"email": "anna@example.com"}, **IP
    )

    assertContains(response, TOO_MANY_REQUESTS)
    assert len(mailoutbox) == 3
