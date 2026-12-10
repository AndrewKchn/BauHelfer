"""A person on the site for the integration tests: their own test client, their own login.

`Visitor(user)` sends GET and POST by URL name, so a test still shows the page and the
method: `anna.get("job_detail", job.pk)`. A named action (`send`, `accept`, …) only for a
form that 3 or more tests send. Each Visitor has its own Client, so Ivan and Anna can act in
one test without logging one shared `client` in and out. A test that checks the request
itself (a list of URLs, HTMX headers) uses `visitor.client`.
"""

from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse


class Visitor:
    def __init__(self, user=None):
        """Logged in as `user`; a guest without one."""
        self.client = Client()
        if user is not None:
            self.client.force_login(user)

    def get(self, name, *args, **extra):
        """GET the page of URL name `name`, e.g. get("job_detail", job.pk)."""
        return self.client.get(reverse(name, args=args), **extra)

    def post(self, name, *args, data=None, **extra):
        """POST `data` to the URL name `name`, e.g. post("job_cancel", job.pk)."""
        return self.client.post(reverse(name, args=args), data or {}, **extra)

    def count_queries(self, name, *args):
        """How many database queries one GET of the page makes; it must answer 200."""
        with CaptureQueriesContext(connection) as queries:
            response = self.get(name, *args)
        assert response.status_code == 200
        return len(queries)

    # --- named actions: forms that 3+ tests send ----------------------------------------

    # chat
    def send(self, application, text):
        """Write a chat message."""
        return self.post("chat", application.pk, data={"text": text})

    # jobs
    def accept(self, application):
        return self.post("application_accept", application.pk)

    def reject(self, application):
        return self.post("application_reject", application.pk)
