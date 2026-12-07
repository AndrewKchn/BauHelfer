"""Integration tests: the job page opens without waiting; HTMX loads the translation.

Ticket #171. Spec: docs/specs/translation-loading.md, iteration 1 (R3-R7, D1, D4-D8),
acceptance criteria AC7-AC14. The Django test client runs no JavaScript: these tests check
the HTML and the HTMX attributes of the "Translating…" card and the page it loads; the
loading itself is checked by hand in a browser (the PR's "How to test"). The translator is
the small class below, chosen through TRANSLATION_BACKEND; it records its calls, so
nothing reaches the network.
"""

from typing import ClassVar

import pytest
from django.conf import settings
from pytest_django.asserts import assertContains, assertNotContains

from translations.backends import TranslationError
from translations.models import Translation
from translations.services import source_hash

from .test_job_detail_views import detail_url
from .test_views import make_employer, make_job

pytestmark = [pytest.mark.django_db, pytest.mark.story(171)]

GERMAN_TEXT = "Trennwand im 3. Stock abreißen, Schutt in den Container tragen."
LABEL = "Translated from German by AI"
TRANSLATING = "Translating…"


class RecordingBackend:
    """A translator that answers "<lang>: <text>" and records each call in `calls`."""

    calls: ClassVar[list] = []

    def translate(self, text, target_lang):
        """Record the call and answer with a made-up translation."""
        self.calls.append((text, target_lang))
        return f"{target_lang}: {text}"


class UnavailableBackend:
    """A translator that cannot answer, as Claude when the API is down."""

    def translate(self, text, target_lang):
        """Raise TranslationError: the page then shows the original."""
        raise TranslationError("APIConnectionError")


@pytest.fixture(autouse=True)
def recording(settings):
    """Use RecordingBackend for every test here, with an empty list of calls."""
    settings.TRANSLATION_BACKEND = f"{__name__}.RecordingBackend"
    RecordingBackend.calls = []
    return RecordingBackend


@pytest.fixture
def employer():
    """An employer whose site is in German."""
    return make_employer("anna@example.com", preferred_language="de")


@pytest.fixture
def job(employer):
    """An open job written in German."""
    return make_job(employer, description=GERMAN_TEXT, original_language="de")


@pytest.fixture
def english(client):
    """The test client as a guest who chose English in the language switcher."""
    client.cookies[settings.LANGUAGE_COOKIE_NAME] = "en"
    return client


def translate_url(job):
    """The job's page with the flag that lets it call the translator (D4)."""
    return f"{detail_url(job)}?translate=1"


# The page without the flag (R3-R5, D5; AC7, AC9, AC12)


def test_page_opens_without_calling_the_translator(english, job, recording):
    """Nothing cached: the page shows the original and "Translating…", no call (AC7).

    1. As an English guest, open the German job's page; no translation is cached
    2. Expect: the original text, "Translating…", no translation and no label
    3. Expect: no translator call
    """
    response = english.get(detail_url(job))

    assertContains(response, GERMAN_TEXT)
    assertContains(response, TRANSLATING)
    assertNotContains(response, f"en: {GERMAN_TEXT}")
    assertNotContains(response, LABEL)
    assert recording.calls == []


def test_pending_card_loads_the_flagged_page(english, job):
    """The "Translating…" card asks HTMX to load its translation at once (AC7, D1).

    1. As an English guest, open the German job's page; nothing cached
    2. Expect: hx-get to the page with ?translate=1, hx-trigger "load", hx-select and
       hx-swap that put the loaded #description in place of this one, aria-busy "true"
    """
    response = english.get(detail_url(job))

    assertContains(response, f'hx-get="{translate_url(job)}"')
    assertContains(response, 'hx-trigger="load"')
    assertContains(response, 'hx-select="#description"')
    assertContains(response, 'hx-swap="outerHTML"')
    assertContains(response, 'aria-busy="true"')


def test_cached_translation_is_in_the_first_response(english, job, recording):
    """A cached translation is shown at once, as before #171 (AC9).

    1. Cache the English translation of the German description
    2. As an English guest, open the job's page
    3. Expect: the translation and its label; no "Translating…", no loading, no call
    """
    Translation.objects.create(
        source_hash=source_hash(GERMAN_TEXT), target_language="en", text="Tear it down."
    )

    response = english.get(detail_url(job))

    assertContains(response, "Tear it down.")
    assertContains(response, LABEL)
    assertNotContains(response, TRANSLATING)
    assertNotContains(response, 'hx-trigger="load"')
    assert recording.calls == []


def test_owner_and_same_language_have_nothing_to_load(employer, job, client):
    """The owner and a reader in the description's language wait for nothing (AC12).

    1. As a German guest, open the German job's page
    2. Log in as its employer, whose language is now English, and open it
    3. Expect: no loading card (hx-trigger "load", aria-busy) on either page; the
       attributes are checked, not "Translating…", which the German page would say in
       German
    """
    client.cookies[settings.LANGUAGE_COOKIE_NAME] = "de"
    as_german = client.get(detail_url(job))
    employer.preferred_language = "en"
    employer.save()
    client.force_login(employer)
    as_owner = client.get(detail_url(job))

    for response in (as_german, as_owner):
        assertNotContains(response, 'hx-trigger="load"')
        assertNotContains(response, "aria-busy")


# The page with the flag (R3, R4, D6; AC8, AC10)


def test_flagged_page_brings_the_translation(english, job, recording):
    """?translate=1 calls the translator and shows the translation with its label (AC8).

    1. As an English guest, open the German job's page with ?translate=1
    2. Expect: the translation and "Translated from German by AI"
    3. Expect: one translator call, with the description into English
    """
    response = english.get(translate_url(job))

    assertContains(response, f"en: {GERMAN_TEXT}")
    assertContains(response, LABEL)
    assert recording.calls == [(GERMAN_TEXT, "en")]


def test_flagged_page_cannot_load_itself_again(english, job):
    """The answer HTMX loads is never "Translating…", so no loop of requests (AC8, D6).

    1. As an English guest, open the German job's page with ?translate=1
    2. Expect: no "Translating…", no hx-trigger "load", no aria-busy
    """
    response = english.get(translate_url(job))

    assertNotContains(response, TRANSLATING)
    assertNotContains(response, 'hx-trigger="load"')
    assertNotContains(response, "aria-busy")


def test_flagged_page_with_a_failing_translator_says_so(english, job, settings):
    """A failed translation shows the original and why, as before #171 (AC10).

    1. The translator raises TranslationError
    2. As an English guest, open the German job's page with ?translate=1
    3. Expect: the original, "Translation is not available right now.", no loading
    """
    settings.TRANSLATION_BACKEND = f"{__name__}.UnavailableBackend"

    response = english.get(translate_url(job))

    assertContains(response, GERMAN_TEXT)
    assertContains(response, "Translation is not available right now.")
    assertNotContains(response, 'hx-trigger="load"')


# Without JavaScript and "Show original" (R6, R7, D7, D8; AC11, AC13)


def test_pending_card_has_a_link_without_javascript(english, job):
    """Without JavaScript the reader can still ask for the translation (AC11, D7).

    1. As an English guest, open the German job's page; nothing cached
    2. Expect: inside <noscript>, a "Show translation" link to the page with ?translate=1
    """
    response = english.get(detail_url(job))

    html = response.content.decode()
    noscript = html[html.index("<noscript>") : html.index("</noscript>")]
    assert f'href="{translate_url(job)}"' in noscript
    assert "Show translation" in noscript


def test_original_links_to_the_flagged_page(english, job, recording):
    """?original=1 shows the original, and "Show translation" goes to ?translate=1 (AC13).

    1. As an English guest, open the German job's page with ?original=1; nothing cached
    2. Expect: the original, "Show translation" linking to ?translate=1, with hx-get to
       the same URL; no "Translating…"
    3. Expect: no translator call
    """
    response = english.get(f"{detail_url(job)}?original=1")

    assertContains(response, GERMAN_TEXT)
    assertContains(
        response, f'href="{translate_url(job)}" hx-get="{translate_url(job)}"'
    )
    assertNotContains(response, TRANSLATING)
    assert recording.calls == []


def test_original_wins_over_the_flag(english, job, recording):
    """?original=1 together with ?translate=1 shows the original, no call (R4).

    1. As an English guest, open the page with ?original=1&translate=1
    2. Expect: the original and "Show translation"; no translator call
    """
    response = english.get(f"{detail_url(job)}?original=1&translate=1")

    assertContains(response, "Show translation")
    assertNotContains(response, f"en: {GERMAN_TEXT}")
    assert recording.calls == []


# Database queries (AC14)


def test_pending_page_needs_the_same_queries(english, job, django_assert_num_queries):
    """A page whose translation is not cached costs the 4 queries of a translated one.

    1. As an English guest, open the German job's page; nothing cached; count queries
    2. Expect: 4 — the job, the photos, the employer's rating and the cache lookup
    """
    with django_assert_num_queries(4):
        english.get(detail_url(job))
