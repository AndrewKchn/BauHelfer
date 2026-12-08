"""What a reader sees of a user's text: the original or a translation, and its label.

Tickets #32 and #33: docs/specs/job-translation.md (R7, R9, D3, D7-D10),
docs/specs/application-translation.md (R1-R3, D5, D12). shown_text() is the rule for any
text: it gets plain values, no model, so the job description, the application messages and
the chat (#36) share it. Each kind of text has a small wrapper that takes the values out of
its model, such as description_for(). The translator (translations.services) only
translates; who sees what is decided here, and the template only draws the result.
"""

from dataclasses import dataclass
from functools import partial

from django.utils.translation import gettext_lazy as _

from apps.translations.services import cached_translations, translate

# One whole sentence per source language: a language name cannot be put into one sentence,
# German says "aus dem Russischen", Russian "с немецкого" (D9). "" is a language not among
# our 7 (D3).
TRANSLATED_FROM = {
    "de": _("Translated from German by AI"),
    "en": _("Translated from English by AI"),
    "ru": _("Translated from Russian by AI"),
    "uk": _("Translated from Ukrainian by AI"),
    "pl": _("Translated from Polish by AI"),
    "ro": _("Translated from Romanian by AI"),
    "tr": _("Translated from Turkish by AI"),
    "": _("Translated by AI"),
}


@dataclass(frozen=True)
class ShownText:
    """The text to show and why it is that one: the rule's answer, drawn by the template.

    `state`: "translated"; "own" (the author reads their text, D7); "same" (written in the
    reader's language, D8); "unavailable" (the translation failed, the original, D10);
    "original" (the reader asked for the original with "Show original", R12); "pending"
    (not in the cache yet, the original while HTMX loads the translation, #171 R2).
    `from_language`: the language the text was written in, "" when unknown.
    Frozen: once the rule has decided, nobody changes the answer.
    """

    text: str
    state: str
    from_language: str

    @property
    def label(self):
        """The line under a translated text, e.g. "Translated from German by AI"."""
        return TRANSLATED_FROM[self.from_language]


def shown_text(
    text, from_language, reader_lang, *, is_author, translated, show_original=False
):
    """`text`, written in `from_language`, as a reader in `reader_lang` should see it.

    `is_author`: the reader wrote it. `show_original`: the reader asked for the original.
    `translated`: a function giving the `Translated` of `text` in `reader_lang`; called
    only when a translation is shown, so the other states cost no translator call. It
    gives None when the translation is not in the cache and the translator may not be
    asked: the original, "pending" (#171, translation-loading.md R2, D3).
    """
    if is_author:
        return ShownText(text, "own", from_language)
    if from_language == reader_lang:
        return ShownText(text, "same", from_language)
    if show_original:
        return ShownText(text, "original", from_language)
    result = translated()
    if result is None:
        return ShownText(text, "pending", from_language)
    if result.ok:
        return ShownText(result.text, "translated", from_language)
    return ShownText(text, "unavailable", from_language)


def description_for(
    job, reader_lang, *, is_owner, show_original=False, translate_now=False
):
    """The description of `job` as a reader in `reader_lang` should see it (#32, R7, R12).

    `is_owner`: the reader is the job's employer, the author of the description.
    `translate_now`: the translator may be asked (the page's ?translate=1, the request
    HTMX makes after the page); otherwise only the cache is read, and a missing
    translation is "pending" (#171, translation-loading.md R3, D6).
    """

    def translated():
        """The translation, from the translator if allowed, else only from the cache."""
        if translate_now:
            return translate(job.description, reader_lang)
        return cached_translations([job.description], reader_lang).get(job.description)

    return shown_text(
        job.description,
        job.original_language,
        reader_lang,
        is_author=is_owner,
        translated=translated,
        show_original=show_original,
    )


def messages_for(applications, reader_lang, *, original_id=None, translate_id=None):
    """Give each application a `shown_message`: its message as the employer should see it.

    #33, application-translation.md R10, R16, D2, D5. The messages that need a translation
    are read from the cache in one query (cached_translations); the rule for each is
    shown_text(). The page is the employer's, never the worker's, so the reader is not the
    author (D6). `original_id`: the application whose "Show original" was pressed; only its
    message is shown as written (D8). `translate_id`: the application whose block HTMX
    loads with ?translate=<id>; only its message may go to the translator, the others not
    in the cache are "pending" (#171, translation-loading.md R9, D10, D12). Returns the
    applications as a list, for the template.
    """
    applications = list(applications)
    needed = [
        a.message
        for a in applications
        if a.original_language != reader_lang and a.pk != original_id
    ]
    translations = cached_translations(needed, reader_lang)
    for application in applications:
        # partial() binds this application's message now: a lambda in a loop would read
        # the loop variable only when called (ruff B023).
        if application.pk == translate_id:
            translated = partial(translate, application.message, reader_lang)
        else:
            # .get(): None, so "pending", when the message is not in the cache.
            translated = partial(translations.get, application.message)
        application.shown_message = shown_text(
            application.message,
            application.original_language,
            reader_lang,
            is_author=False,
            translated=translated,
            show_original=application.pk == original_id,
        )
    return applications
