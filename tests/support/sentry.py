"""A fake `sentry_sdk.init` for every test (#73, docs/specs/error-monitoring.md D9).

The real one patches Django and logging for the rest of the test process and starts a
thread that sends events. conftest.py puts this fake in its place before every test, so
loading production.py only records the options it would start Sentry with.
"""


class FakeSentryInit:
    """Stands in for `sentry_sdk.init`: records the keyword arguments of every call."""

    def __init__(self):
        self.calls = []

    def __call__(self, **options):
        self.calls.append(options)

    @property
    def options(self):
        """The options of the one call; fails if Sentry was started not once."""
        assert len(self.calls) == 1, f"sentry_sdk.init called {len(self.calls)} times"
        return self.calls[0]
