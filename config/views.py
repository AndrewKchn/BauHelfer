"""Views of the project itself, not of one app."""

from django.http import Http404


class SentryCheckError(Exception):
    """Raised on purpose by /sentry-check/: proves errors reach Sentry, not a bug (D10).

    Our own class, so the issue in Sentry is titled by it and is never mistaken for a real
    bug, or grouped near one (#73, error-monitoring.md D10).
    """


def sentry_check(request):
    """Fail on purpose, so the error must show up in Sentry (#73, error-monitoring.md D8).

    Render's free plan has no shell, so a request is the only way to cause an error on the
    live site. Only a superuser gets the error; for everyone else, logged in or not, the
    page does not exist (404, no redirect to the login page).
    """
    if not request.user.is_superuser:
        raise Http404
    # A 500 here, an event in Sentry from production; the text is the issue's title there.
    raise SentryCheckError("Test error from /sentry-check/, not a bug")
