"""A person on the site for the integration tests: their own test client, their own login.

`Visitor(user)` sends GET and POST by URL name, so a test still shows the page and the
method: `as_employer.get("job_detail", job.pk)`. A named action (`send`, `apply`) only where it hides
the form's field names. Each Visitor has its own Client, so Ivan and Anna can act in
one test without logging one shared `client` in and out. A test that checks the request
itself (a list of URLs, HTMX headers) uses `visitor.client`.
"""

from django.conf import settings
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse


class Visitor:
    def __init__(self, user=None, language=None):
        """Logged in as `user`; a guest without one. `language`: the code chosen in the
        language switcher (its cookie), e.g. "de"."""
        self.client = Client()
        if user is not None:
            self.client.force_login(user)
        if language is not None:
            self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = language

    def get(self, name, *args, data=None, **extra):
        """GET the page of URL name `name`, e.g. get("job_detail", job.pk); `data` is the
        query string, e.g. data={"district": "sendling"}."""
        return self.client.get(reverse(name, args=args), data, **extra)

    def post(self, name, *args, data=None, **extra):
        """POST `data` to the URL name `name`, e.g. post("job_cancel", job.pk)."""
        return self.client.post(reverse(name, args=args), data or {}, **extra)

    def count_queries(self, name, *args):
        """How many database queries one GET of the page makes; it must answer 200."""
        with CaptureQueriesContext(connection) as queries:
            response = self.get(name, *args)
        assert response.status_code == 200
        return len(queries)

    # --- named actions: only where they hide the form's field names ------------------

    # chat
    def send(self, application, text):
        """Write a chat message."""
        return self.post("chat", application.pk, data={"text": text})

    # jobs
    def apply(self, job, *, workers, message=None, **extra):
        """Send the apply form: `workers` I bring, and a message to the employer if
        given (an empty one is still sent)."""
        data = {"workers_offered": workers}
        if message is not None:
            data["message"] = message
        return self.post("job_apply", job.pk, data=data, **extra)

    # reviews
    def review(self, application, *, rating=None, tags=None, **extra):
        """Send the review form: stars and tags, each only if given."""
        data = {}
        if rating is not None:
            data["rating"] = rating
        if tags is not None:
            data["tags"] = tags
        return self.post("review_create", application.pk, data=data, **extra)
