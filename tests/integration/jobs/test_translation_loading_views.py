"""Integration tests: the job page opens without waiting; HTMX loads the translation.

Ticket #171. Spec: docs/specs/translation-loading.md, iteration 1 (R3-R7, D1, D4-D8),
acceptance criteria AC7-AC14; iteration 2, the application messages on the employer's
page (R10-R12, D10-D12), AC17-AC21. The Django test client runs no JavaScript: these tests check
the HTML and the HTMX attributes of the "Translating…" card and the page it loads; the
loading itself is checked by hand in a browser (the PR's "How to test"). The translator is
the small class below, chosen through TRANSLATION_BACKEND; it records its calls, so
nothing reaches the network.
"""

from typing import ClassVar

import pytest
from pytest_django.asserts import assertContains, assertNotContains

from apps.jobs.models import Application
from apps.translations.backends import TranslationError
from apps.translations.models import Translation
from apps.translations.services import source_hash
from tests.support.factories import detail_url, make_employer, make_job, make_worker
from tests.support.visitor import Visitor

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
def as_english_guest():
    """A guest who chose English in the language switcher."""
    return Visitor(language="en")


def translate_url(job):
    """The job's page with the flag that lets it call the translator (D4)."""
    return f"{detail_url(job)}?translate=1"


# The page without the flag (R3-R5, D5; AC7, AC9, AC12)


def test_page_opens_without_calling_the_translator(as_english_guest, job, recording):
    """Nothing cached: the page shows the original and "Translating…", no call (AC7).

    1. As an English guest, open the German job's page; no translation is cached
    2. Expect: the original text, "Translating…", no translation and no label
    3. Expect: no translator call
    """
    response = as_english_guest.get("job_detail", job.pk)

    assertContains(response, GERMAN_TEXT)
    assertContains(response, TRANSLATING)
    assertNotContains(response, f"en: {GERMAN_TEXT}")
    assertNotContains(response, LABEL)
    assert recording.calls == []


def test_pending_card_loads_the_flagged_page(as_english_guest, job):
    """The "Translating…" card asks HTMX to load its translation at once (AC7, D1).

    1. As an English guest, open the German job's page; nothing cached
    2. Expect: hx-get to the page with ?translate=1, hx-trigger "load", hx-select and
       hx-swap that put the loaded #description in place of this one, aria-busy "true"
    """
    response = as_english_guest.get("job_detail", job.pk)

    assertContains(response, f'hx-get="{translate_url(job)}"')
    assertContains(response, 'hx-trigger="load"')
    assertContains(response, 'hx-select="#description"')
    assertContains(response, 'hx-swap="outerHTML"')
    assertContains(response, 'aria-busy="true"')


def test_cached_translation_is_in_the_first_response(as_english_guest, job, recording):
    """A cached translation is shown at once, as before #171 (AC9).

    1. Cache the English translation of the German description
    2. As an English guest, open the job's page
    3. Expect: the translation and its label; no "Translating…", no loading, no call
    """
    Translation.objects.create(
        source_hash=source_hash(GERMAN_TEXT), target_language="en", text="Tear it down."
    )

    response = as_english_guest.get("job_detail", job.pk)

    assertContains(response, "Tear it down.")
    assertContains(response, LABEL)
    assertNotContains(response, TRANSLATING)
    assertNotContains(response, 'hx-trigger="load"')
    assert recording.calls == []


def test_owner_and_same_language_have_nothing_to_load(employer, job):
    """The owner and a reader in the description's language wait for nothing (AC12).

    1. As a German guest, open the German job's page
    2. Log in as its employer, whose language is now English, and open it
    3. Expect: no loading card (hx-trigger "load", aria-busy) on either page; the
       attributes are checked, not "Translating…", which the German page would say in
       German
    """
    german_page = Visitor(language="de").get("job_detail", job.pk)
    employer.preferred_language = "en"
    employer.save()
    owner_page = Visitor(employer).get("job_detail", job.pk)

    for response in (german_page, owner_page):
        assertNotContains(response, 'hx-trigger="load"')
        assertNotContains(response, "aria-busy")


# The page with the flag (R3, R4, D6; AC8, AC10)


def test_flagged_page_brings_the_translation(as_english_guest, job, recording):
    """?translate=1 calls the translator and shows the translation with its label (AC8).

    1. As an English guest, open the German job's page with ?translate=1
    2. Expect: the translation and "Translated from German by AI"
    3. Expect: one translator call, with the description into English
    """
    response = as_english_guest.get("job_detail", job.pk, data={"translate": 1})

    assertContains(response, f"en: {GERMAN_TEXT}")
    assertContains(response, LABEL)
    assert recording.calls == [(GERMAN_TEXT, "en")]


def test_flagged_page_cannot_load_itself_again(as_english_guest, job):
    """The answer HTMX loads is never "Translating…", so no loop of requests (AC8, D6).

    1. As an English guest, open the German job's page with ?translate=1
    2. Expect: no "Translating…", no hx-trigger "load", no aria-busy
    """
    response = as_english_guest.get("job_detail", job.pk, data={"translate": 1})

    assertNotContains(response, TRANSLATING)
    assertNotContains(response, 'hx-trigger="load"')
    assertNotContains(response, "aria-busy")


def test_flagged_page_with_a_failing_translator_says_so(
    as_english_guest, job, settings
):
    """A failed translation shows the original and why, as before #171 (AC10).

    1. The translator raises TranslationError
    2. As an English guest, open the German job's page with ?translate=1
    3. Expect: the original, "Translation is not available right now.", no loading
    """
    settings.TRANSLATION_BACKEND = f"{__name__}.UnavailableBackend"

    response = as_english_guest.get("job_detail", job.pk, data={"translate": 1})

    assertContains(response, GERMAN_TEXT)
    assertContains(response, "Translation is not available right now.")
    assertNotContains(response, 'hx-trigger="load"')


# Without JavaScript and "Show original" (R6, R7, D7, D8; AC11, AC13)


def test_pending_card_has_a_link_without_javascript(as_english_guest, job):
    """Without JavaScript the reader can still ask for the translation (AC11, D7).

    1. As an English guest, open the German job's page; nothing cached
    2. Expect: inside <noscript>, a "Show translation" link to the page with ?translate=1
    """
    response = as_english_guest.get("job_detail", job.pk)

    html = response.content.decode()
    noscript = html[html.index("<noscript>") : html.index("</noscript>")]
    assert f'href="{translate_url(job)}"' in noscript
    assert "Show translation" in noscript


def test_original_links_to_the_flagged_page(as_english_guest, job, recording):
    """?original=1 shows the original, and "Show translation" goes to ?translate=1 (AC13).

    1. As an English guest, open the German job's page with ?original=1; nothing cached
    2. Expect: the original, "Show translation" linking to ?translate=1, with hx-get to
       the same URL; no "Translating…"
    3. Expect: no translator call
    """
    response = as_english_guest.get("job_detail", job.pk, data={"original": 1})

    assertContains(response, GERMAN_TEXT)
    assertContains(
        response, f'href="{translate_url(job)}" hx-get="{translate_url(job)}"'
    )
    assertNotContains(response, TRANSLATING)
    assert recording.calls == []


def test_original_wins_over_the_flag(as_english_guest, job, recording):
    """?original=1 together with ?translate=1 shows the original, no call (R4).

    1. As an English guest, open the page with ?original=1&translate=1
    2. Expect: the original and "Show translation"; no translator call
    """
    response = as_english_guest.get(
        "job_detail", job.pk, data={"original": 1, "translate": 1}
    )

    assertContains(response, "Show translation")
    assertNotContains(response, f"en: {GERMAN_TEXT}")
    assert recording.calls == []


# Database queries (AC14)


def test_pending_page_needs_the_same_queries(
    as_english_guest, job, django_assert_num_queries
):
    """A page whose translation is not cached costs the 4 queries of a translated one.

    1. As an English guest, open the German job's page; nothing cached; count queries
    2. Expect: 4 — the job, the photos, the employer's rating and the cache lookup
    """
    with django_assert_num_queries(4):
        as_english_guest.get("job_detail", job.pk)


# The application messages on the employer's page (R10-R12, D10-D12; AC17-AC21)

UKRAINIAN = "Ми вдвох, 5 років демонтажу."


@pytest.fixture
def klaus_user():
    """An employer whose site is in English."""
    return make_employer("klaus@example.com", preferred_language="en")


@pytest.fixture
def as_english_employer(klaus_user):
    """That employer on the site, logged in."""
    return Visitor(klaus_user)


@pytest.fixture
def his_job(klaus_user):
    """An open job of that employer, in English: its description needs no translation."""
    return make_job(klaus_user, original_language="en")


@pytest.fixture
def andrii(his_job):
    """A Ukrainian application to his job; its message is not cached in English."""
    return apply(his_job, "andrii@example.com", UKRAINIAN, "uk")


def apply(job, email, message, language):
    """A saved application from a new worker, with its message in `language`."""
    return Application.objects.create(
        job=job, worker=make_worker(email), message=message, original_language=language
    )


def block(response, application):
    """The HTML of the message block #message-<id>: its opening tag and what is inside."""
    html = response.content.decode()
    start = html.index(f'id="message-{application.pk}"')
    return html[html.rindex("<div", 0, start) : html.index("</div>", start)]


def test_employer_page_opens_without_calling_the_translator(
    as_english_employer, his_job, andrii, recording
):
    """A message not cached: its original and "Translating…", no call (AC17).

    1. Open the job's page as its English employer; the Ukrainian message is not cached
    2. Expect: the original message, "Translating…", no translation
    3. Expect: no translator call
    """
    response = as_english_employer.get("job_detail", his_job.pk)

    assertContains(response, f"“{UKRAINIAN}”")
    assertContains(response, TRANSLATING)
    assertNotContains(response, f"en: {UKRAINIAN}")
    assert recording.calls == []


def test_pending_message_loads_only_itself(as_english_employer, his_job, andrii):
    """The pending block asks HTMX for the page with ?translate=<its id> (AC17, D10).

    1. Open the job's page as its English employer; the message is not cached
    2. Expect: in #message-<id>, hx-get to ?translate=<id>, hx-trigger "load",
       hx-select "#message-<id>", hx-swap "outerHTML" and aria-busy "true"
    """
    url = f"{detail_url(his_job)}?translate={andrii.pk}"

    html = block(as_english_employer.get("job_detail", his_job.pk), andrii)

    assert f'hx-get="{url}"' in html
    assert 'hx-trigger="load"' in html
    assert f'hx-select="#message-{andrii.pk}"' in html
    assert 'hx-swap="outerHTML"' in html
    assert 'aria-busy="true"' in html


def test_flagged_page_translates_only_that_message(
    as_english_employer, his_job, andrii, recording
):
    """?translate=<id> translates that message; another one is still pending (AC18, D12).

    1. Save a second Ukrainian application, not cached either
    2. Open the page with ?translate=<first id>
    3. Expect: the first translated with its label, its block without hx-trigger "load"
    4. Expect: the second block still loading itself
    5. Expect: one translator call, for the first message
    """
    olena = apply(his_job, "olena@example.com", "Я одна.", "uk")

    response = as_english_employer.get(
        "job_detail", his_job.pk, data={"translate": andrii.pk}
    )

    first = block(response, andrii)
    assert f"en: {UKRAINIAN}" in first
    assert "Translated from Ukrainian by AI" in first
    assert 'hx-trigger="load"' not in first
    assert 'hx-trigger="load"' in block(response, olena)
    assert recording.calls == [(UKRAINIAN, "en")]


@pytest.mark.parametrize("value", ["abc", "other-job"])
def test_wrong_translate_id_changes_nothing(
    as_english_employer, his_job, andrii, recording, value
):
    """A letter or another job's application id: the page as without it (AC19).

    1. Save an application to another job of the same employer
    2. Open the page with ?translate=abc or ?translate=<the other job's application id>
    3. Expect: 200, the message still loading itself, no translator call
    """
    other_job = make_job(his_job.employer, original_language="en")
    other = apply(other_job, "olena@example.com", "Я одна.", "uk")
    flag = other.pk if value == "other-job" else value

    response = as_english_employer.get(
        "job_detail", his_job.pk, data={"translate": flag}
    )

    assert response.status_code == 200
    assert 'hx-trigger="load"' in block(response, andrii)
    assert recording.calls == []


def test_message_links_go_to_its_flag(as_english_employer, his_job, andrii):
    """<noscript> and "Show translation" go to ?translate=<id>#application-<id> (AC20).

    1. Open the job's page as its employer; the message is not cached
    2. Expect: the <noscript> link of its block goes to ?translate=<id>#application-<id>
    3. Open the page with ?original=<id>
    4. Expect: "Show translation" with that href, and hx-get without the anchor
    """
    url = f"{detail_url(his_job)}?translate={andrii.pk}"
    href = f'href="{url}#application-{andrii.pk}"'

    pending = block(as_english_employer.get("job_detail", his_job.pk), andrii)
    noscript = pending[pending.index("<noscript>") : pending.index("</noscript>")]
    assert href in noscript

    original = block(
        as_english_employer.get("job_detail", his_job.pk, data={"original": andrii.pk}),
        andrii,
    )
    assert f'{href} hx-get="{url}"' in original


def test_queries_do_not_grow_with_pending_messages(
    as_english_employer, his_job, andrii
):
    """Pending messages cost no query each: 1 or 3 of them, the same count (AC21).

    1. With one pending message, count the page's queries
    2. Save 2 more applications, not cached either; count again
    3. Expect: the same number of queries (no "N+1")
    """
    with_one = as_english_employer.count_queries("job_detail", his_job.pk)

    apply(his_job, "ion@example.com", "Suntem doi.", "ro")
    apply(his_job, "piotr@example.com", "Jest nas dwóch.", "pl")
    with_three = as_english_employer.count_queries("job_detail", his_job.pk)

    assert with_three == with_one
