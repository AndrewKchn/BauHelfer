"""Shared data for the chat tests (#35): a fixed "now", small builders and the fixtures.

The fixtures (frozen clock, Anna the employer, Ivan the worker, his accepted application)
reach the chat tests through the conftest.py of tests/unit/chat/ and tests/integration/chat/;
a fixture in a test file wins over them (#172).
"""

import datetime
from zoneinfo import ZoneInfo

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.chat.models import Message
from apps.jobs.models import Application
from tests.support.factories import make_employer, make_job, make_worker

# A fixed "now": 17 November 2026, 10:00 in Munich.
MUNICH = ZoneInfo("Europe/Berlin")
NOW = datetime.datetime(2026, 11, 17, 10, 0, tzinfo=MUNICH)
TODAY = NOW.date()
DAY = datetime.timedelta(days=1)


def apply(employer, worker, status="accepted", date=TODAY):
    """`worker`'s application to a new job of `employer` on `date`."""
    taken = 1 if status in ("accepted", "cancelled") else 0
    return Application.objects.create(
        job=make_job(employer, date=date),
        worker=worker,
        status=status,
        workers_accepted=taken,
    )


def write(application, sender, text, at=NOW, language="en"):
    """Save a message of `sender`, sent at `at`, written in `language`.

    English by default: the site language of both users of conftest.py, so the chat page
    has nothing to translate (#36). The translation tests write their own messages.
    """
    message = Message.objects.create(
        application=application, sender=sender, text=text, original_language=language
    )
    Message.objects.filter(pk=message.pk).update(created_at=at)
    return message


def chat_url(application):
    """The chat page of `application`."""
    return reverse("chat", args=[application.pk])


@pytest.fixture(autouse=True)
def frozen_now(monkeypatch):
    """Fix the clock at NOW, so the test does not depend on when it runs."""
    monkeypatch.setattr(timezone, "now", lambda: NOW)


@pytest.fixture
def employer():
    """Anna Huber, the employer of the job."""
    return make_employer("anna@example.com", name="Anna Huber")


@pytest.fixture
def worker():
    """Ivan Petrenko, the worker."""
    user = make_worker("ivan@example.com")
    user.name = "Ivan Petrenko"
    user.save()
    return user


@pytest.fixture
def application(employer, worker):
    """Ivan's accepted application to Anna's job today."""
    return apply(employer, worker)
