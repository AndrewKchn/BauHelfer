"""Views of the project itself, not of one app."""

from django.http import Http404


def sentry_check(request):
    """Fail on purpose, so the error must show up in Sentry (#73, error-monitoring.md D8).

    Render's free plan has no shell, so a request is the only way to cause an error on the
    live site. Only a superuser gets the error; for everyone else, logged in or not, the
    page does not exist (404, no redirect to the login page).
    """
    if not request.user.is_superuser:
        raise Http404
    return 1 / 0  # ZeroDivisionError: a 500 here, an event in Sentry from production
