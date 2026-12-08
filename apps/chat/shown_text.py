"""Chat messages as their reader should see them: the original or a translation (#36).

docs/specs/chat-translation.md, layer 3 "wrapper" (R4, D5, D6). The rule itself is
jobs.shown_text.shown_text(), shared with the job descriptions and the application
messages; this module only takes the values out of a Message. Unlike a job page, a chat
page holds the texts of both people, so whether the reader is the author is asked for
each message.
"""

from functools import partial

from apps.jobs.shown_text import shown_text
from apps.translations.services import cached_translations, translate


def chat_messages_for(
    messages, reader, reader_lang, *, original_id=None, translate_id=None
):
    """Give each message a `shown` (ShownText): its text as `reader` should see it.

    The messages that need a translation (the other person's, not in `reader_lang`, not
    the one shown as written) are read from the cache in one query (cached_translations,
    D6); they were translated when sent (D1), so normally they are there.
    `original_id`: the message whose "Show original" was pressed; only it is shown as
    written (R12, D8). `translate_id`: the message whose bubble HTMX loads with
    ?translate=<id>; only it may go to the translator, the others not in the cache are
    "pending" (#171, translation-loading.md R13). Returns the messages as a list.
    """
    messages = list(messages)
    needed = [
        m.text
        for m in messages
        if m.sender_id != reader.pk
        and m.original_language != reader_lang
        and m.pk != original_id
    ]
    translations = cached_translations(needed, reader_lang)
    for message in messages:
        message.shown = shown_text(
            message.text,
            message.original_language,
            reader_lang,
            is_author=message.sender_id == reader.pk,
            translated=_translated(
                message.text, reader_lang, translations, message.pk == translate_id
            ),
            show_original=message.pk == original_id,
        )
    return messages


def chat_previews_for(chats, reader, reader_lang, *, translate_id=None):
    """Give each row of "Chats" a `shown_last`: its last message as `reader` should see it.

    #36, chat-translation.md R15, D11, D12. A row carries the last message's text, language
    and sender as plain values (`last_text`, `last_language`, `last_sender_id`, annotated by
    ChatListView); None for a chat without messages. The previews that need a translation
    come from the cache in one query; they were translated when sent (D1), so normally
    they are there. `translate_id`: the application whose row HTMX loads with
    ?translate=<id>; only its preview may go to the translator, the others not in the
    cache are "pending" (#171, translation-loading.md R17). Returns the chats as a list.
    """
    chats = list(chats)
    needed = [
        c.last_text
        for c in chats
        if c.last_text
        and c.last_sender_id != reader.pk
        and c.last_language != reader_lang
    ]
    translations = cached_translations(needed, reader_lang)
    for chat in chats:
        if not chat.last_text:
            chat.shown_last = None
            continue
        chat.shown_last = shown_text(
            chat.last_text,
            chat.last_language,
            reader_lang,
            is_author=chat.last_sender_id == reader.pk,
            translated=_translated(
                chat.last_text, reader_lang, translations, chat.pk == translate_id
            ),
        )
    return chats


def _translated(text, reader_lang, translations, now):
    """The `translated` function shown_text() asks: translate() when `now` (the request
    HTMX makes for this one text), else the cache only; None, so "pending", when it is not
    there (#171, translation-loading.md R13, R17). partial() binds the text now, not the
    loop variable of the caller (ruff B023).
    """
    if now:
        return partial(translate, text, reader_lang)
    return partial(translations.get, text)
