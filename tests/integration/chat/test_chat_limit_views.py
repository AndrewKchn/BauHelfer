"""Integration tests: the chat page refuses the 11th message in a minute (#91).

Each test goes through the whole stack: middleware, URL, view, form, template, cache and
database. Spec: docs/specs/rate-limits.md, iteration 2 (R10, R11). The counters themselves
are unit-tested in tests/unit/chat/test_chat_limits.py.
"""

from typing import ClassVar

import pytest
from pytest_django.asserts import assertContains, assertRedirects

from apps.chat.models import Message
from tests.support.cache_clock import clock  # noqa: F401 (a fixture)
from tests.support.chat import chat_url
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(91)]

TOO_FAST = "You are sending messages too fast. Please wait a little and try again."


class CountingBackend:
    """A translator that counts how often Claude would be asked for a language."""

    detections: ClassVar[int] = 0

    def translate(self, text, target_lang):
        """Not needed here: both users read English."""
        return text

    def detect_language(self, text):
        """Count the call; the text is English."""
        CountingBackend.detections += 1
        return "en"


@pytest.fixture(autouse=True)
def counting(settings):
    """Use CountingBackend for every test here, from zero."""
    settings.TRANSLATION_BACKEND = f"{__name__}.CountingBackend"
    CountingBackend.detections = 0
    return CountingBackend


def test_the_eleventh_message_in_a_minute_is_not_sent(worker, application, counting):
    """Ten messages go; the 11th shows "too fast", keeps its text, costs nothing (R11).

    1. Ivan sends ten messages in his chat
    2. Expect: each one redirects back to the chat
    3. Ivan sends an 11th, "Number 11"
    4. Expect: the chat page with "too fast" under the field and "Number 11" still in it
    5. Expect: ten messages saved; Claude asked for the language ten times, not eleven
    """
    as_worker = Visitor(worker)
    for n in range(10):
        response = as_worker.send(application, f"Number {n + 1}")
        assertRedirects(response, chat_url(application), fetch_redirect_response=False)

    response = as_worker.send(application, "Number 11")

    assertContains(response, TOO_FAST)
    assertContains(response, "Number 11</textarea>")
    assert Message.objects.count() == 10
    assert counting.detections == 10


def test_a_minute_later_the_message_goes(worker, application, clock):  # noqa: F811
    """After the minute Ivan can send again (R10, D10).

    1. Ivan sends ten messages, then an 11th (refused)
    2. Move the clock just past one minute; Ivan sends the 11th again
    3. Expect: a redirect back to the chat; eleven messages saved
    """
    as_worker = Visitor(worker)
    for n in range(11):
        as_worker.send(application, f"Number {n + 1}")

    clock.forward(minutes=1, seconds=1)
    response = as_worker.send(application, "Number 11")

    assertRedirects(response, chat_url(application), fetch_redirect_response=False)
    assert Message.objects.count() == 11


def test_an_empty_message_is_not_counted(worker, application):
    """A message the form refuses (empty) does not use up the minute (R11).

    1. Ivan sends an empty message five times, then ten real ones
    2. Expect: all ten real ones are saved
    """
    as_worker = Visitor(worker)
    for _ in range(5):
        as_worker.send(application, "   ")
    for n in range(10):
        as_worker.send(application, f"Number {n + 1}")

    assert Message.objects.count() == 10
