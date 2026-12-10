"""Integration tests: the chat and "Chats" open without waiting; HTMX loads translations.

Ticket #171. Spec: docs/specs/translation-loading.md, iteration 3 (R14-R16, R18, D13-D15),
acceptance criteria AC25-AC31. The Django test client runs no JavaScript: these tests check
the HTML and the HTMX attributes of the pending blocks and the pages they load; the loading
itself is checked by hand in a browser (the PR's "How to test"). The translator is the
small class below, chosen through TRANSLATION_BACKEND; it records its calls, so nothing
reaches the network. Anna, the employer, reads in English; the messages are Ivan's, in
Ukrainian, not cached unless a test caches them.
"""

from typing import ClassVar

import pytest
from pytest_django.asserts import assertContains, assertNotContains

from apps.chat.models import Message
from apps.translations.models import Translation
from apps.translations.services import source_hash
from tests.support.chat import apply, chat_url
from tests.support.factories import make_worker
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(171)]

UKRAINIAN = "Чи є біля будинку парковка?"
LABEL = "Translated from Ukrainian by AI"
TRANSLATING = "Translating…"
CHATS_URL = "/chat/"


class RecordingBackend:
    """A translator that answers "<lang>: <text>" and records each call in `calls`."""

    calls: ClassVar[list] = []

    def translate(self, text, target_lang):
        """Record the call and answer with a made-up translation."""
        self.calls.append((text, target_lang))
        return f"{target_lang}: {text}"


@pytest.fixture(autouse=True)
def recording(settings):
    """Use RecordingBackend for every test here, with an empty list of calls."""
    settings.TRANSLATION_BACKEND = f"{__name__}.RecordingBackend"
    RecordingBackend.calls = []
    return RecordingBackend


@pytest.fixture
def as_employer(employer):
    """A browser logged in as Anna, whose site is in English."""
    return Visitor(employer)


def say(application, sender, text, language="uk"):
    """A saved chat message of `sender`, written in `language`."""
    return Message.objects.create(
        application=application, sender=sender, text=text, original_language=language
    )


@pytest.fixture
def question(application, worker):
    """Ivan's Ukrainian question, its English translation not cached."""
    return say(application, worker, UKRAINIAN)


def block(response, message):
    """The HTML of the message's bubble #message-<id>, up to the next bubble."""
    html = response.content.decode()
    start = html.rindex("<div", 0, html.index(f'id="message-{message.pk}"'))
    end = html.find('<div class="chat chat-', start + 1)
    return html[start : end if end != -1 else len(html)]


def translate_url(application, message):
    """The chat with the flag that lets it translate `message` (R14)."""
    return f"{chat_url(application)}?translate={message.pk}"


# The chat (R14, R15; AC25-AC28)


def test_chat_opens_without_calling_the_translator(
    as_employer, application, question, recording
):
    """A message not cached: the original and "Translating…", no call (AC25).

    1. Open the chat as Anna; Ivan's Ukrainian question is not cached in English
    2. Expect: the original, "Translating…", no translation
    3. Expect: no translator call
    """
    response = as_employer.get("chat", application.pk)

    assertContains(response, UKRAINIAN)
    assertContains(response, TRANSLATING)
    assertNotContains(response, f"en: {UKRAINIAN}")
    assert recording.calls == []


def test_pending_message_loads_only_itself(as_employer, application, question):
    """The pending bubble asks HTMX for the chat with ?translate=<its id> (AC25).

    1. Open the chat as Anna; the question is not cached
    2. Expect: in #message-<id>, hx-get to ?translate=<id>, hx-trigger "load",
       hx-select "#message-<id>", hx-swap "outerHTML" and aria-busy "true"
    """
    html = block(as_employer.get("chat", application.pk), question)

    assert f'hx-get="{translate_url(application, question)}"' in html
    assert 'hx-trigger="load"' in html
    assert f'hx-select="#message-{question.pk}"' in html
    assert 'hx-swap="outerHTML"' in html
    assert 'aria-busy="true"' in html


def test_flagged_chat_translates_only_that_message(
    as_employer, application, worker, question, recording
):
    """?translate=<id> translates that message; another one is still pending (AC26).

    1. Save a second Ukrainian message of Ivan, not cached either
    2. Open the chat as Anna with ?translate=<the question's id>
    3. Expect: the question translated with its label, its bubble without hx-trigger "load"
    4. Expect: the second bubble still loading itself; one translator call
    """
    thanks = say(application, worker, "Дякую!")

    response = as_employer.get("chat", application.pk, data={"translate": question.pk})

    first = block(response, question)
    assert f"en: {UKRAINIAN}" in first
    assert LABEL in first
    assert 'hx-trigger="load"' not in first
    assert 'hx-trigger="load"' in block(response, thanks)
    assert recording.calls == [(UKRAINIAN, "en")]


@pytest.mark.parametrize("value", ["abc", "other-chat"])
def test_wrong_translate_id_changes_nothing(
    as_employer, application, employer, question, recording, value
):
    """A letter or another chat's message id: status 200, no call (AC27).

    1. Save a message in another chat of Anna's
    2. Open the chat with ?translate=abc or ?translate=<that message's id>
    3. Expect: 200, the question still loading itself, no translator call
    """
    other = apply(employer, make_worker("olena@example.com"))
    elsewhere = say(other, other.worker, "Я одна.")
    flag = elsewhere.pk if value == "other-chat" else value

    response = as_employer.get("chat", application.pk, data={"translate": flag})

    assert response.status_code == 200
    assert 'hx-trigger="load"' in block(response, question)
    assert recording.calls == []


def test_message_links_go_to_its_flag(as_employer, application, question):
    """<noscript> and "Show translation" go to ?translate=<id>#message-<id> (AC28).

    1. Open the chat as Anna; the question is not cached
    2. Expect: the <noscript> link of its bubble goes to ?translate=<id>#message-<id>
    3. Open the chat with ?original=<id>
    4. Expect: "Show translation" with that href, and hx-get without the anchor
    """
    url = translate_url(application, question)
    href = f'href="{url}#message-{question.pk}"'

    pending = block(as_employer.get("chat", application.pk), question)
    noscript = pending[pending.index("<noscript>") : pending.index("</noscript>")]
    assert href in noscript

    original = block(
        as_employer.get("chat", application.pk, data={"original": question.pk}),
        question,
    )
    assert f'{href} hx-get="{url}"' in original


# The poll (R16, D13; AC29)


def test_poll_draws_a_message_still_missing_as_pending_again(
    as_employer, application, worker, question
):
    """A poll that brings a new message draws a still missing translation as pending.

    1. Ivan sends a second message after the question; nothing is cached
    2. Poll as Anna with ?after=<the question's id>
    3. Expect: 200 with the whole list; the question's bubble loads itself again (D13)
    """
    say(application, worker, "Дякую!")

    response = as_employer.get("chat", application.pk, data={"after": question.pk})

    assert response.status_code == 200
    assert 'hx-trigger="load"' in block(response, question)


def test_poll_brings_a_loaded_translation_translated(
    as_employer, application, worker, question
):
    """A translation cached by the time of the poll comes translated (R16).

    1. Cache the question's English translation, as its loading request does
    2. Ivan sends a second message; poll as Anna with ?after=<the question's id>
    3. Expect: the question translated, its bubble not loading
    """
    Translation.objects.create(
        source_hash=source_hash(UKRAINIAN), target_language="en", text="Any parking?"
    )
    say(application, worker, "Дякую!")

    response = as_employer.get("chat", application.pk, data={"after": question.pk})

    first = block(response, question)
    assert "Any parking?" in first
    assert 'hx-trigger="load"' not in first


# "Chats" (R17, R18, D14, D15; AC30)


def preview(response, application):
    """The opening tag of the row's preview #preview-<application id> and its text."""
    html = response.content.decode()
    start = html.rindex("<p", 0, html.index(f'id="preview-{application.pk}"'))
    return html[start : html.index("</p>", start)]


def test_chats_opens_without_calling_the_translator(
    as_employer, application, question, recording
):
    """A preview not cached: the original, loading itself, no call (AC30, D14, D15).

    1. Open "Chats" as Anna; the question is not cached
    2. Expect: the original in #preview-<application id>, with hx-get to
       ?translate=<application id>, hx-trigger "load", hx-select "#preview-<id>",
       hx-swap "outerHTML" and aria-busy "true"
    3. Expect: no "Translating…" and no <noscript> in the row; no translator call
    """
    response = as_employer.get("chat_list")

    html = preview(response, application)
    assert UKRAINIAN in html
    assert f'hx-get="{CHATS_URL}?translate={application.pk}"' in html
    assert 'hx-trigger="load"' in html
    assert f'hx-select="#preview-{application.pk}"' in html
    assert 'hx-swap="outerHTML"' in html
    assert 'aria-busy="true"' in html
    assertNotContains(response, TRANSLATING)
    assertNotContains(response, "<noscript>")
    assert recording.calls == []


def test_flagged_chats_translates_that_preview(
    as_employer, application, question, recording
):
    """?translate=<application id> gives that row's preview translated (AC30).

    1. Open "Chats" as Anna with ?translate=<the application's id>
    2. Expect: the translation in the row, not loading itself; one translator call
    """
    response = as_employer.get("chat_list", data={"translate": application.pk})

    html = preview(response, application)
    assert f"en: {UKRAINIAN}" in html
    assert 'hx-trigger="load"' not in html
    assert recording.calls == [(UKRAINIAN, "en")]


# Database queries (AC31)


def test_chat_queries_do_not_grow_with_pending_messages(
    as_employer, application, worker, question
):
    """Pending messages cost no query each: 1 or 3 of them, the same count.

    1. With one pending message, count the chat's queries
    2. Ivan sends 2 more, not cached either; count again
    3. Expect: the same number
    """
    with_one = as_employer.count_queries("chat", application.pk)

    say(application, worker, "Дякую!")
    say(application, worker, "До завтра.")
    with_three = as_employer.count_queries("chat", application.pk)

    assert with_three == with_one


def test_chats_queries_do_not_grow_with_pending_previews(
    as_employer, application, employer, question
):
    """Pending previews cost no query each: 1 or 3 chats, the same count.

    1. With one pending preview, count the queries of "Chats"
    2. Add two chats of Anna with other workers' Ukrainian messages; count again
    3. Expect: the same number
    """
    with_one = as_employer.count_queries("chat_list")

    for email in ("olena@example.com", "taras@example.com"):
        other = apply(employer, make_worker(email))
        say(other, other.worker, f"Привіт від {email}")
    with_three = as_employer.count_queries("chat_list")

    assert with_three == with_one
