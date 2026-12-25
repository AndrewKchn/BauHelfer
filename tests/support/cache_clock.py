"""A clock for Django's cache that a test moves forward by hand (#91).

The rate limits of docs/specs/rate-limits.md end when their cache entry expires, and
LocMemCache reads time.time() for that. Use in a test module:

    from tests.support.cache_clock import clock  # noqa: F401 (a fixture)
"""

import datetime

import pytest
from django.core.cache.backends import base, locmem


class Clock:
    """What time.time() returns inside the cache; forward() moves it."""

    def __init__(self):
        self.now = 1_000_000.0

    def time(self):
        """What time.time() returns inside the cache."""
        return self.now

    def forward(self, **delta):
        """Move the clock, e.g. forward(minutes=15)."""
        self.now += datetime.timedelta(**delta).total_seconds()


@pytest.fixture
def clock(monkeypatch):
    """The cache reads this clock instead of the real time (it calls time.time())."""
    fake = Clock()
    monkeypatch.setattr(locmem, "time", fake)
    monkeypatch.setattr(base, "time", fake)
    return fake
