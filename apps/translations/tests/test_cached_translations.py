"""Unit tests: cached_translations() reads the cache and never asks the translator.

Ticket #171. Spec: docs/specs/translation-loading.md, iteration 1 (R1, D2), acceptance
criteria AC1-AC3. A page shows what is cached and leaves the rest to a second request, so
this function must never wait for Claude. The translator is the small class below, chosen
through TRANSLATION_BACKEND; it records its calls, so a call would be seen.
"""

from typing import ClassVar

import pytest

from apps.translations.models import Translation
from apps.translations.services import Translated, cached_translations, source_hash

pytestmark = [pytest.mark.django_db, pytest.mark.story(171)]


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


def cache(text, lang, translated):
    """Save a translation as translate() would."""
    Translation.objects.create(
        source_hash=source_hash(text), target_language=lang, text=translated
    )


def test_only_cached_texts_come_back(recording):
    """A cached text comes back translated; a text not in the cache is left out (AC1).

    1. Cache the German translation of one text, not of another
    2. Ask for both in German
    3. Expect: only the cached one, with ok true; no translator call
    """
    cache("Ми вдвох.", "de", "Wir sind zu zweit.")

    result = cached_translations(["Ми вдвох.", "Suntem trei."], "de")

    assert result == {"Ми вдвох.": Translated("Wir sind zu zweit.", ok=True)}
    assert recording.calls == []


def test_a_translation_into_another_language_is_not_used(recording):
    """The cache row of another language does not count for this reader (AC1).

    1. Cache a Polish translation of a text
    2. Ask for the text in German
    3. Expect: nothing, and no translator call
    """
    cache("Suntem trei.", "pl", "Jest nas trzech.")

    assert cached_translations(["Suntem trei."], "de") == {}
    assert recording.calls == []


def test_many_texts_cost_one_query(django_assert_num_queries):
    """Any number of texts are looked up in one query (AC2).

    1. Cache two of three texts in German
    2. Ask for all three, counting the queries
    3. Expect: 1 query, the two cached ones in the result
    """
    texts = ["Ми вдвох.", "Suntem trei.", "Mam samochód."]
    cache(texts[0], "de", "Wir sind zu zweit.")
    cache(texts[1], "de", "Wir sind zu dritt.")

    with django_assert_num_queries(1):
        result = cached_translations(texts, "de")

    assert set(result) == {texts[0], texts[1]}


def test_no_texts_cost_no_query(django_assert_num_queries):
    """An empty list asks the database nothing (AC2).

    1. Ask for no texts, counting the queries
    2. Expect: an empty result, 0 queries
    """
    with django_assert_num_queries(0):
        assert cached_translations([], "de") == {}


def test_empty_text_is_itself():
    """An empty text needs no translation, as in translate() (AC3).

    1. Ask for an empty text and one of spaces in German
    2. Expect: each comes back as it is, with ok true
    """
    result = cached_translations(["", "  "], "de")

    assert result == {"": Translated("", ok=True), "  ": Translated("  ", ok=True)}


def test_unknown_language_is_an_error():
    """A language that is not one of the site's raises ValueError, as in translate() (AC3).

    1. Ask for a text in "xx"
    2. Expect: ValueError
    """
    with pytest.raises(ValueError, match="xx"):
        cached_translations(["Suntem trei."], "xx")
