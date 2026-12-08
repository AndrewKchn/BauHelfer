"""Unit tests: a translation that is not cached yet is "pending", not waited for.

Ticket #171. Spec: docs/specs/translation-loading.md, iteration 1 (R2, R3, D3, D6),
acceptance criteria AC4 and AC5 (AC6, the translator path with `translate_now`, is in
test_descriptions.py); iteration 2 (R9, D10, D12), AC15 and AC16. shown_text() learns the
state "pending"; description_for() asks only the cache unless `translate_now` is given,
messages_for() only for the message of `translate_id`. The translator is the small class below, chosen
through TRANSLATION_BACKEND; it records its calls, so a call would be seen.
"""

from typing import ClassVar

import pytest

from apps.jobs.models import Application
from apps.jobs.shown_text import ShownText, description_for, messages_for, shown_text
from apps.translations.models import Translation
from apps.translations.services import source_hash

from .test_application import make_worker
from .test_views import make_employer, make_job

pytestmark = [pytest.mark.story(171)]

GERMAN_TEXT = "Trennwand im 3. Stock abreißen, Schutt in den Container tragen."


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
def job(db):
    """An open job written in German."""
    employer = make_employer("anna@example.com", preferred_language="de")
    return make_job(employer, description=GERMAN_TEXT, original_language="de")


def not_cached():
    """Stands in for a cache lookup that found nothing: the translator may not be asked."""


# The rule (R2, D3; AC4)


def test_not_cached_is_pending():
    """No translation in the cache gives the original, state "pending".

    1. Ask for a German text as a Polish reader; the lookup finds nothing (None)
    2. Expect: the original, state "pending", from "de"
    """
    result = shown_text(GERMAN_TEXT, "de", "pl", is_author=False, translated=not_cached)

    assert result == ShownText(GERMAN_TEXT, "pending", "de")


@pytest.mark.parametrize(
    ("reader", "is_author", "show_original", "state"),
    [
        ("pl", True, False, "own"),
        ("de", False, False, "same"),
        ("pl", False, True, "original"),
    ],
    ids=["author", "same-language", "show-original"],
)
def test_other_states_are_never_pending(reader, is_author, show_original, state):
    """The author, the same language and "Show original" come before "pending".

    1. Ask as the author, as a German reader, and with show_original; nothing cached
    2. Expect: "own", "same" and "original", as before #171
    """
    result = shown_text(
        GERMAN_TEXT,
        "de",
        reader,
        is_author=is_author,
        translated=not_cached,
        show_original=show_original,
    )

    assert result.state == state


# The description (R3; AC5)


def test_description_not_cached_is_pending_without_a_call(job, recording):
    """Without translate_now, a description not in the cache is pending, no call.

    1. Ask for the German job's description in Polish; nothing is cached
    2. Expect: the original, state "pending", from "de"
    3. Expect: no translator call
    """
    result = description_for(job, "pl", is_owner=False)

    assert result == ShownText(GERMAN_TEXT, "pending", "de")
    assert recording.calls == []


def test_cached_description_is_translated_at_once(job, recording):
    """A description whose translation is cached is shown translated, no call.

    1. Cache the Polish translation of the German description
    2. Ask for it in Polish, without translate_now
    3. Expect: the cached translation, state "translated"; no translator call
    """
    Translation.objects.create(
        source_hash=source_hash(GERMAN_TEXT),
        target_language="pl",
        text="Ścianę zburzyć.",
    )

    result = description_for(job, "pl", is_owner=False)

    assert result == ShownText("Ścianę zburzyć.", "translated", "de")
    assert recording.calls == []


# The application messages (R9, D10, D12; AC15, AC16)

UKRAINIAN = "Ми вдвох, 5 років демонтажу."


def apply(job, email, message, language):
    """A saved application from a new worker, with its message in `language`."""
    return Application.objects.create(
        job=job, worker=make_worker(email), message=message, original_language=language
    )


def test_messages_not_cached_are_pending_without_a_call(job, recording):
    """Without translate_id, a message not in the cache is pending, a cached one is not.

    1. Save two Ukrainian applications; cache the German translation of the second
    2. Ask for their messages as a German reader
    3. Expect: the first in the original, "pending"; the second translated
    4. Expect: no translator call
    """
    andrii = apply(job, "andrii@example.com", UKRAINIAN, "uk")
    olena = apply(job, "olena@example.com", "Я одна.", "uk")
    Translation.objects.create(
        source_hash=source_hash("Я одна."), target_language="de", text="Ich allein."
    )

    first, second = messages_for([andrii, olena], "de")

    assert first.shown_message == ShownText(UKRAINIAN, "pending", "uk")
    assert second.shown_message == ShownText("Ich allein.", "translated", "uk")
    assert recording.calls == []


def test_translate_id_translates_only_that_message(job, recording):
    """translate_id lets the translator translate that message only (D12).

    1. Save two Ukrainian applications, nothing cached
    2. Ask for their messages as a German reader, with the second one's id
    3. Expect: the first still "pending"; the second translated by the translator
    4. Expect: one translator call, for the second message
    """
    andrii = apply(job, "andrii@example.com", UKRAINIAN, "uk")
    olena = apply(job, "olena@example.com", "Я одна.", "uk")

    first, second = messages_for([andrii, olena], "de", translate_id=olena.pk)

    assert first.shown_message.state == "pending"
    assert second.shown_message == ShownText("de: Я одна.", "translated", "uk")
    assert recording.calls == [("Я одна.", "de")]
