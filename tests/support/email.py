"""An email backend that fails, for the tests of what happens when a send fails (#27, #81).

Settings name it by its path, "tests.support.email.FailingBackend" (#172).
"""

from typing import override

from django.core.mail.backends.base import BaseEmailBackend


class FailingBackend(BaseEmailBackend):
    """An email backend that fails like a provider that is down, naming the address."""

    @override
    def send_messages(self, email_messages):
        raise ConnectionError("Brevo refused the email to ivan@example.com")
