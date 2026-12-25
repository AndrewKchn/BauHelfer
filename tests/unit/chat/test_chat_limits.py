"""Unit tests: at most 10 chat messages a minute and 100 a day per user (#91).

docs/specs/rate-limits.md, iteration 2 (R10-R12, D9). The counters are the RateLimit of
iteration 1; the chat page that uses them is in tests/integration/chat/.
"""

import datetime

import pytest

from apps.accounts.models import User
from apps.chat.limits import PER_DAY, PER_MINUTE, message_limit_error
from tests.support.cache_clock import clock  # noqa: F401 (a fixture)

pytestmark = [pytest.mark.django_db, pytest.mark.story(91)]

TOO_FAST = "You are sending messages too fast. Please wait a little and try again."
DAY_USED_UP = "You have sent 100 messages today. Please continue tomorrow."


@pytest.fixture
def ivan():
    """A worker who writes in a chat."""
    return User.objects.create_user(email="ivan@example.com", role=User.Role.WORKER)


def send(user, times, every_minute=None):
    """Ask to send `times` messages, ten a minute on the clock `every_minute`; the answers."""
    answers = []
    for n in range(times):
        if every_minute is not None and n and n % 10 == 0:
            every_minute.forward(minutes=1, seconds=1)
        answers.append(message_limit_error(user))
    return answers


def chat_records(caplog):
    """The records of our chat app."""
    return [r for r in caplog.records if r.name.startswith("apps.chat")]


def test_the_limits_of_the_spec():
    """10 messages a minute and 100 a day (R10, D9).

    1. Read the two chat limits
    2. Expect: 10 in one minute, 100 in one day
    """
    assert (PER_MINUTE.limit, PER_MINUTE.period) == (10, datetime.timedelta(minutes=1))
    assert (PER_DAY.limit, PER_DAY.period) == (100, datetime.timedelta(days=1))


def test_the_eleventh_message_in_a_minute_is_refused(ivan):
    """Ten messages go; the 11th in the same minute reads "too fast" (R10, R11).

    1. Ivan sends 11 messages at once
    2. Expect: ten times no error, then the "too fast" message
    """
    assert send(ivan, 11) == [None] * 10 + [TOO_FAST]


def test_a_minute_later_he_can_write_again(ivan, clock):  # noqa: F811 (the fixture)
    """The minute's count ends one minute after its first message (R10, D10).

    1. Ivan sends ten messages
    2. Move the clock just past one minute
    3. Expect: the next message goes
    """
    send(ivan, 10)

    clock.forward(minutes=1, seconds=1)

    assert message_limit_error(ivan) is None


def test_the_hundred_and_first_message_in_a_day_is_refused(ivan, clock):  # noqa: F811
    """Ten a minute for ten minutes: then the day is used up (R10, R11).

    1. Ivan sends 100 messages, ten a minute
    2. A minute later he sends one more
    3. Expect: the 100 went; the 101st reads the day message
    """
    assert send(ivan, 100, clock) == [None] * 100

    clock.forward(minutes=1, seconds=1)

    assert message_limit_error(ivan) == DAY_USED_UP


def test_when_both_are_used_up_the_day_is_named(ivan, clock):  # noqa: F811
    """The 100th message also fills its minute: the reason is the day (R11).

    Waiting a minute would not help, so "too fast" would send him back for nothing.

    1. Ivan sends 100 messages, ten a minute; the last ten in the same minute
    2. Right away he sends one more
    3. Expect: the day message, not "too fast"
    """
    send(ivan, 100, clock)

    assert message_limit_error(ivan) == DAY_USED_UP


def test_the_day_ends_24_hours_after_its_first_message(ivan, clock):  # noqa: F811
    """The day's count is 24 hours from its first message, not the calendar day (R10).

    1. Ivan sends 100 messages, ten a minute
    2. Move the clock to just past 24 hours after the first one
    3. Expect: the next message goes
    """
    send(ivan, 100, clock)

    clock.forward(days=1)

    assert message_limit_error(ivan) is None


def test_a_refused_message_is_not_counted(ivan, clock):  # noqa: F811
    """Messages refused as too fast do not use up the day (D10).

    1. Ivan sends ten messages, then 50 more in the same minute (all refused)
    2. A minute later he keeps sending, ten a minute
    3. Expect: 90 more go before the day message: the day counted only 10 so far
    """
    send(ivan, 60)
    clock.forward(minutes=1, seconds=1)

    answers = send(ivan, 91, clock)

    assert answers == [None] * 90 + [DAY_USED_UP]


def test_each_user_has_their_own_count(ivan):
    """Ivan's ten messages do not slow down Anna (R10: the key is the user).

    1. Ivan sends ten messages
    2. Anna sends one
    3. Expect: Anna's goes
    """
    anna = User.objects.create_user(email="anna@example.com", role=User.Role.EMPLOYER)
    send(ivan, 10)

    assert message_limit_error(anna) is None


def test_reaching_the_minute_limit_is_logged_once(ivan, caplog):
    """One WARNING with the user id when the 10th message reaches the limit (R12).

    1. Ivan sends 12 messages at once
    2. Expect: one record "Chat limit reached: user_id=<id> limit=minute", a WARNING
    """
    send(ivan, 12)

    [record] = chat_records(caplog)
    assert record.levelname == "WARNING"
    assert record.getMessage() == f"Chat limit reached: user_id={ivan.pk} limit=minute"


def test_reaching_the_day_limit_is_logged(ivan, clock, caplog):  # noqa: F811
    """The 100th message of the day writes "limit=day" (R12).

    1. Ivan sends 100 messages, ten a minute
    2. Expect: a record "Chat limit reached: user_id=<id> limit=day"
    """
    send(ivan, 100, clock)

    messages = [r.getMessage() for r in chat_records(caplog)]
    assert f"Chat limit reached: user_id={ivan.pk} limit=day" in messages
