"""Unit tests: chat messages and "Chats" previews not cached yet are "pending".

Ticket #171. Spec: docs/specs/translation-loading.md, iteration 3 (R13, R17, D13-D15),
acceptance criteria AC22-AC24. chat_messages_for() and chat_previews_for() read only the
cache, and ask the translator only for the message or row of `translate_id`. The
translator is the small class below, chosen through TRANSLATION_BACKEND; it records its
calls, so a call would be seen.
"""

from types import SimpleNamespace
from typing import ClassVar

import pytest

from apps.chat.models import Message
from apps.chat.shown_text import chat_messages_for, chat_previews_for
from apps.jobs.shown_text import ShownText
from apps.translations.models import Translation
from apps.translations.services import source_hash

pytestmark = [pytest.mark.django_db, pytest.mark.story(171)]

UKRAINIAN = "Чи є біля будинку парковка?"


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


def say(application, sender, text, language):
    """A saved chat message of `sender`, written in `language`."""
    return Message.objects.create(
        application=application, sender=sender, text=text, original_language=language
    )


def cache(text, lang, translated):
    """Save a translation as translate() would."""
    Translation.objects.create(
        source_hash=source_hash(text), target_language=lang, text=translated
    )


# The chat (R13; AC22, AC23)


def test_messages_not_cached_are_pending_without_a_call(
    application, employer, worker, recording
):
    """Without translate_id, the other person's message not in the cache is pending.

    1. Save Ivan's Ukrainian question (not cached), his "Дякую!" (cached in German) and
       Anna's own Ukrainian line
    2. Ask for the messages as Anna, reading German
    3. Expect: the question "pending", "Дякую!" translated, Anna's line "own"
    4. Expect: no translator call
    """
    question = say(application, worker, UKRAINIAN, "uk")
    thanks = say(application, worker, "Дякую!", "uk")
    own = say(application, employer, "Так, у дворі.", "uk")
    cache("Дякую!", "de", "Danke!")

    messages = chat_messages_for([question, thanks, own], employer, "de")

    assert [m.shown for m in messages] == [
        ShownText(UKRAINIAN, "pending", "uk"),
        ShownText("Danke!", "translated", "uk"),
        ShownText("Так, у дворі.", "own", "uk"),
    ]
    assert recording.calls == []


def test_translate_id_translates_only_that_message(
    application, employer, worker, recording
):
    """translate_id lets the translator translate that message only (R13).

    1. Save two Ukrainian messages of Ivan, nothing cached
    2. Ask for them as Anna, reading German, with the second one's id
    3. Expect: the first still "pending", the second translated
    4. Expect: one translator call, for the second
    """
    first = say(application, worker, UKRAINIAN, "uk")
    second = say(application, worker, "Дякую!", "uk")

    messages = chat_messages_for(
        [first, second], employer, "de", translate_id=second.pk
    )

    assert messages[0].shown.state == "pending"
    assert messages[1].shown == ShownText("de: Дякую!", "translated", "uk")
    assert recording.calls == [("Дякую!", "de")]


# "Chats" (R17; AC24)


def row(pk, text, language, sender):
    """A row of "Chats" as its query gives it: the application's pk and the last
    message's text, language and sender."""
    return SimpleNamespace(
        pk=pk, last_text=text, last_language=language, last_sender_id=sender.pk
    )


def test_previews_not_cached_are_pending_without_a_call(employer, worker, recording):
    """Without translate_id, a preview not in the cache is pending; a cached one is not.

    1. Two rows as Anna reads them in German: Ivan's question (not cached) and his
       "Дякую!" (cached)
    2. Ask for the previews
    3. Expect: the first "pending", the second translated; no translator call
    """
    cache("Дякую!", "de", "Danke!")
    rows = [row(1, UKRAINIAN, "uk", worker), row(2, "Дякую!", "uk", worker)]

    chats = chat_previews_for(rows, employer, "de")

    assert [c.shown_last for c in chats] == [
        ShownText(UKRAINIAN, "pending", "uk"),
        ShownText("Danke!", "translated", "uk"),
    ]
    assert recording.calls == []


def test_translate_id_translates_only_that_preview(employer, worker, recording):
    """translate_id lets the translator translate that row's preview only (R17).

    1. Two rows of Ivan's Ukrainian messages, nothing cached
    2. Ask for the previews as Anna, reading German, with the second row's pk
    3. Expect: the first "pending", the second translated; one translator call
    """
    rows = [row(1, UKRAINIAN, "uk", worker), row(2, "Дякую!", "uk", worker)]

    chats = chat_previews_for(rows, employer, "de", translate_id=2)

    assert chats[0].shown_last.state == "pending"
    assert chats[1].shown_last == ShownText("de: Дякую!", "translated", "uk")
    assert recording.calls == [("Дякую!", "de")]
