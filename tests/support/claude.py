"""A fake `anthropic` client and API answers for the Claude translator tests (#31, #34).

Moved here from test_claude_backend.py, which test_claude_detect.py imported them from
(#172). No test reaches the network or costs money.
"""

from types import SimpleNamespace
from typing import override

import httpx2  # the HTTP library of `anthropic`: its errors carry its requests


def answer(*texts, stop_reason="end_turn", thinking=False):
    """A response as the API returns it: text blocks, the stop reason and token counts."""
    blocks = [SimpleNamespace(type="text", text=text) for text in texts]
    if thinking:  # Haiku 5.5 may start with a thinking block (empty text by default)
        blocks.insert(0, SimpleNamespace(type="thinking", thinking=""))
    usage = SimpleNamespace(input_tokens=120, output_tokens=45)
    return SimpleNamespace(content=blocks, stop_reason=stop_reason, usage=usage)


class FakeClient:
    """Stands in for anthropic.Anthropic: client.messages.create() records and answers."""

    def __init__(self, response):
        self.requests = []
        self.messages = SimpleNamespace(create=self.create)
        self.response = response

    def create(self, **request):
        """Record the request's arguments; return the prepared response."""
        self.requests.append(request)
        return self.response


API_REQUEST = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")


def api_status_error(error_class, status):
    """An error of `error_class` as the API raises it for an answer with `status`."""
    response = httpx2.Response(status, request=API_REQUEST)
    return error_class("error", response=response, body=None)


class RaisingClient(FakeClient):
    """A client whose messages.create() raises `error`."""

    def __init__(self, error):
        super().__init__(response=None)
        self.error = error

    @override
    def create(self, **request):
        raise self.error
