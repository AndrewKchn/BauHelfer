"""Unit tests: counters that slow down password guessing and email flooding (#91).

docs/specs/rate-limits.md, iteration 1. The counters live in Django's cache; every test
starts with an empty one (D11, the autouse fixture in conftest.py).
"""

import datetime

import pytest
from django.core.cache import cache
from django.test import RequestFactory

from apps.accounts.forms import LoginForm
from apps.accounts.models import User
from apps.accounts.ratelimit import (
    LOGIN_BY_EMAIL,
    LOGIN_BY_IP,
    RateLimit,
    allow_email_request,
    client_ip,
)
from tests.support.cache_clock import clock  # noqa: F401 (a fixture)

pytestmark = [pytest.mark.django_db, pytest.mark.story(91)]

PASSWORD = "Gerüst-2026-Munich"
BLOCKED = "Too many failed login attempts. Please try again in 15 minutes or reset your password."


@pytest.fixture
def anna():
    """A confirmed, active worker who can log in."""
    return User.objects.create_user(
        email="anna@example.com", password=PASSWORD, role=User.Role.WORKER
    )


def request_from(ip=None):
    """A POST request as it comes through Render's proxy from `ip` (None: no proxy)."""
    headers = {"HTTP_X_FORWARDED_FOR": ip} if ip else {}
    return RequestFactory().post("/accounts/login/", **headers)


def log_in(email, password="wrong", ip="203.0.113.7"):
    """Submit the login form once; return the form."""
    form = LoginForm(request_from(ip), data={"username": email, "password": password})
    form.is_valid()
    return form


def app_records(caplog):
    """The records our accounts app wrote, without Django's own ones."""
    return [r for r in caplog.records if r.name.startswith("apps.accounts")]


# --- RateLimit (R1) -------------------------------------------------------------------


def test_limit_is_exceeded_from_the_maximum_on():
    """A limit of 5 is exceeded after the 5th hit, not before (R1).

    1. Hit a limit of 5 four times
    2. Expect: not exceeded
    3. Hit it a fifth time
    4. Expect: exceeded
    """
    limit = RateLimit("test", 5, datetime.timedelta(minutes=15))
    for _ in range(4):
        limit.hit("key")

    assert not limit.is_exceeded("key")
    limit.hit("key")
    assert limit.is_exceeded("key")


def test_hit_tells_only_when_the_limit_is_reached():
    """hit() returns True once: on the hit that reaches the limit (R1, R7).

    1. Hit a limit of 3 four times
    2. Expect: False, False, True, False
    """
    limit = RateLimit("test", 3, datetime.timedelta(minutes=15))

    assert [limit.hit("key") for _ in range(4)] == [False, False, True, False]


def test_count_ends_one_period_after_the_first_hit(clock):  # noqa: F811 (the fixture)
    """The period starts at the first hit; later hits do not make it longer (D10).

    1. Hit a limit of 5 once, then four more times 14 minutes later
    2. Expect: exceeded
    3. Move the clock to just past 15 minutes after the first hit
    4. Expect: not exceeded any more
    """
    limit = RateLimit("test", 5, datetime.timedelta(minutes=15))
    limit.hit("key")
    clock.forward(minutes=14)
    for _ in range(4):
        limit.hit("key")
    assert limit.is_exceeded("key")

    clock.forward(minutes=1, seconds=1)

    assert not limit.is_exceeded("key")


def test_reset_clears_the_count():
    """reset() starts the count from zero (R1, R6).

    1. Hit a limit of 2 twice, then reset it
    2. Expect: not exceeded; one more hit still does not exceed it
    """
    limit = RateLimit("test", 2, datetime.timedelta(minutes=15))
    limit.hit("key")
    limit.hit("key")

    limit.reset("key")

    assert not limit.is_exceeded("key")
    limit.hit("key")
    assert not limit.is_exceeded("key")


@pytest.mark.story(179)
def test_a_period_that_ends_between_add_and_incr_counts_one(monkeypatch):
    """The count expires between add() and incr(): the try starts a new period (D10).

    1. Make the cache's incr() fail once, as when the key expired just before it
    2. Hit a limit of 1
    3. Expect: reached and exceeded: the hit was counted as 1 and stored
    """
    limit = RateLimit("test", 1, datetime.timedelta(minutes=15))
    real_incr = cache.incr
    calls = []

    def incr_that_misses_once(key, *args, **kwargs):
        calls.append(key)
        if len(calls) == 1:
            cache.delete(key)  # the period ended right here
            raise ValueError(f"Key '{key}' not found")
        return real_incr(key, *args, **kwargs)

    monkeypatch.setattr(cache, "incr", incr_that_misses_once)

    assert limit.hit("key") is True
    assert limit.is_exceeded("key")


def test_an_empty_key_is_never_counted():
    """Without a key (no IP) the limit is skipped (R1, D3).

    1. Hit a limit of 1 with an empty key three times
    2. Expect: never reached, never exceeded
    """
    limit = RateLimit("test", 1, datetime.timedelta(minutes=15))

    assert [limit.hit("") for _ in range(3)] == [False, False, False]
    assert not limit.is_exceeded("")


def test_limits_with_other_names_count_apart():
    """Two limits never share a count, even for the same key (R1).

    1. Hit limit "a" once (its maximum is 1)
    2. Expect: "a" exceeded, "b" with the same key not
    """
    a = RateLimit("a", 1, datetime.timedelta(minutes=15))
    b = RateLimit("b", 1, datetime.timedelta(minutes=15))

    a.hit("key")

    assert a.is_exceeded("key")
    assert not b.is_exceeded("key")


def test_the_limits_of_the_spec():
    """Login: 5 failures per email, 30 per IP, both in 15 minutes (R2, D2).

    1. Read the two login limits
    2. Expect: 5 and 30, 15 minutes each
    """
    assert (LOGIN_BY_EMAIL.limit, LOGIN_BY_EMAIL.period) == (
        5,
        datetime.timedelta(minutes=15),
    )
    assert (LOGIN_BY_IP.limit, LOGIN_BY_IP.period) == (
        30,
        datetime.timedelta(minutes=15),
    )


# --- The visitor's IP (R4) ------------------------------------------------------------


def test_ip_is_the_leftmost_forwarded_address():
    """The IP is the first address of X-Forwarded-For (R4, D3).

    1. Make a request with "X-Forwarded-For: 203.0.113.7, 10.0.0.1"
    2. Expect: 203.0.113.7
    """
    assert client_ip(request_from("203.0.113.7, 10.0.0.1")) == "203.0.113.7"


def test_without_a_proxy_there_is_no_ip():
    """Without X-Forwarded-For the IP is empty, not the proxy's address (R4, D3).

    1. Make a request without X-Forwarded-For (REMOTE_ADDR is still set)
    2. Expect: an empty IP
    """
    assert client_ip(request_from(None)) == ""


# --- Login (R5-R7) --------------------------------------------------------------------


def test_after_five_failures_even_the_right_password_is_refused(anna):
    """5 wrong passwords block the email; the right one is refused too (R5, D5).

    1. Log in as Anna with a wrong password five times
    2. Log in with her right password
    3. Expect: the form is invalid with the block message only
    """
    for _ in range(5):
        log_in("anna@example.com")

    form = log_in("anna@example.com", PASSWORD)

    assert form.non_field_errors() == [BLOCKED]


def test_four_failures_do_not_block(anna):
    """Up to 4 wrong passwords the right one still works (R2).

    1. Log in as Anna with a wrong password four times
    2. Log in with her right password
    3. Expect: the form is valid
    """
    for _ in range(4):
        log_in("anna@example.com")

    assert log_in("anna@example.com", PASSWORD).is_valid()


def test_an_unknown_email_is_blocked_with_the_same_message():
    """An address without an account is counted and blocked the same way (R3, R5).

    1. Log in six times as nobody@example.com
    2. Expect: the 6th try reads the block message, as a real account would
    """
    for _ in range(5):
        log_in("nobody@example.com")

    assert log_in("nobody@example.com").non_field_errors() == [BLOCKED]


def test_the_email_counts_in_any_capitals_and_spaces(anna):
    """ " Anna@Example.COM " and "anna@example.com" share one counter (R3).

    1. Fail five times as " Anna@Example.COM "
    2. Log in as anna@example.com with the right password
    3. Expect: refused with the block message
    """
    for _ in range(5):
        log_in(" Anna@Example.COM ")

    assert log_in("anna@example.com", PASSWORD).non_field_errors() == [BLOCKED]


def test_thirty_failures_from_one_ip_block_every_email(anna):
    """30 failures from one IP, each with another address, block that IP (R2, D2).

    1. From 203.0.113.7 fail once each with 30 different addresses
    2. Log in as Anna with her right password from the same IP
    3. Expect: refused with the block message
    4. Log in as Anna from another IP
    5. Expect: the form is valid
    """
    for n in range(30):
        log_in(f"guess{n}@example.com")

    assert log_in("anna@example.com", PASSWORD).non_field_errors() == [BLOCKED]
    assert log_in("anna@example.com", PASSWORD, ip="198.51.100.1").is_valid()


def test_without_a_proxy_the_ip_limit_is_skipped(anna):
    """Without X-Forwarded-For many failures do not block other addresses (R4, D3).

    1. Without the header fail once each with 30 different addresses
    2. Log in as Anna with her right password, also without the header
    3. Expect: the form is valid
    """
    for n in range(30):
        log_in(f"guess{n}@example.com", ip=None)

    assert log_in("anna@example.com", PASSWORD, ip=None).is_valid()


def test_a_successful_login_resets_the_email_counter(anna):
    """Logging in starts the email's count from zero (R6).

    1. Fail four times as Anna, log in, fail four times again
    2. Log in with the right password
    3. Expect: the form is valid
    """
    for _ in range(4):
        log_in("anna@example.com")
    log_in("anna@example.com", PASSWORD)
    for _ in range(4):
        log_in("anna@example.com")

    assert log_in("anna@example.com", PASSWORD).is_valid()


def test_a_successful_login_keeps_the_ip_counter(anna):
    """Logging in does not reset the IP's count (R6, D6).

    1. From one IP fail 29 times with other addresses, log in as Anna, fail once more
    2. Log in as Anna from the same IP
    3. Expect: refused with the block message
    """
    for n in range(29):
        log_in(f"guess{n}@example.com")
    log_in("anna@example.com", PASSWORD)
    log_in("guess29@example.com")

    assert log_in("anna@example.com", PASSWORD).non_field_errors() == [BLOCKED]


def test_a_refused_try_is_not_counted(anna):
    """Tries at a blocked email do not count for the IP (D10).

    Otherwise a script knocking at one blocked account would block everyone behind the same
    IP (a dormitory Wi-Fi, D2).

    1. From one IP fail five times as Bob (blocked), then try 26 more times as Bob
    2. Log in as Anna with her right password from the same IP
    3. Expect: the form is valid: only 5 failures counted for the IP, not 31
    """
    for _ in range(31):
        log_in("bob@example.com")

    assert log_in("anna@example.com", PASSWORD).is_valid()


def test_the_start_of_a_block_is_logged_once_with_the_user_id(anna, caplog):
    """One WARNING "Login blocked: user_id=<id>" when the 5th failure blocks (R7, D7).

    1. Fail six times as Anna
    2. Expect: exactly one "Login blocked" record, a WARNING with Anna's id
    3. Expect: the email is in no record
    """
    for _ in range(6):
        log_in("anna@example.com")

    [record] = [r for r in app_records(caplog) if "blocked" in r.getMessage()]
    assert record.levelname == "WARNING"
    assert record.getMessage() == f"Login blocked: user_id={anna.pk}"
    assert "anna@example.com" not in caplog.text


def test_the_block_of_an_unknown_email_is_logged_without_it(caplog):
    """An address without an account is logged as "unknown account" (R7).

    1. Fail five times as nobody@example.com
    2. Expect: one WARNING "Login blocked: unknown account"; the address in no record
    """
    for _ in range(5):
        log_in("nobody@example.com")

    [record] = [r for r in app_records(caplog) if "blocked" in r.getMessage()]
    assert record.getMessage() == "Login blocked: unknown account"
    assert "nobody@example.com" not in caplog.text


def test_the_block_of_an_ip_is_logged_without_the_ip(caplog):
    """The 30th failure from one IP writes "Login blocked by IP", never the IP (R7).

    1. From 203.0.113.7 fail once each with 30 different addresses
    2. Expect: one WARNING "Login blocked by IP"; the IP in no record
    """
    for n in range(30):
        log_in(f"guess{n}@example.com")

    [record] = [r for r in app_records(caplog) if "by IP" in r.getMessage()]
    assert record.levelname == "WARNING"
    assert record.getMessage() == "Login blocked by IP"
    assert "203.0.113.7" not in caplog.text


# --- Emails: password reset and "Send the link again" (R8) -----------------------------


def test_five_email_requests_per_address():
    """The 6th email request for one address in 15 minutes is refused (R8, D8).

    1. Ask five times for an email to anna@example.com
    2. Expect: all five allowed
    3. Ask a sixth time, as " ANNA@example.com "
    4. Expect: refused
    """
    request = request_from("203.0.113.7")

    assert all(allow_email_request(request, "anna@example.com") for _ in range(5))
    assert not allow_email_request(request, " ANNA@example.com ")


def test_thirty_email_requests_per_ip():
    """The 31st email request from one IP is refused, whatever the address (R8, D8).

    1. From 203.0.113.7 ask once each for 30 different addresses
    2. Ask for a new address from the same IP, then from another IP
    3. Expect: refused from the same IP, allowed from the other
    """
    for n in range(30):
        allow_email_request(request_from("203.0.113.7"), f"user{n}@example.com")

    assert not allow_email_request(request_from("203.0.113.7"), "new@example.com")
    assert allow_email_request(request_from("198.51.100.1"), "new@example.com")


def test_email_requests_and_logins_count_apart(anna):
    """Five email requests for Anna do not block her login (R2: separate limits).

    1. Ask five times for an email to anna@example.com
    2. Log in as Anna with her right password
    3. Expect: the form is valid
    """
    for _ in range(5):
        allow_email_request(request_from("203.0.113.7"), "anna@example.com")

    assert log_in("anna@example.com", PASSWORD).is_valid()
