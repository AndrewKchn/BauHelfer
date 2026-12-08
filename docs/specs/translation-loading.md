# Spec: a missing translation loads after the page (#171)

Status: **agreed**. I decided D1 and D10 on 2026-12-07 and D13 on 2026-12-08. D2–D9,
D11–D12 and D14–D15 are Claude's defaults, which I accepted on 2026-12-07 and 2026-12-08,
before the tests of their iteration.

Marks: **(mine, date)** — my decision; **(Claude's default, accepted)** — Claude's default
that I accepted; **(Claude's recommendation)** — what Claude advised where I chose
otherwise.

## Goal

A translation is made inside the page's request (ADR-0006), so a reader whose language is
not in the cache yet waits for Claude before the page opens: usually 1–2 seconds, up to
about 20. After #171 a page never calls the translator: a text whose translation is cached
is shown translated, as now; any other text is shown in the original with the line
"Translating…", and HTMX loads its translation with a second request right after the page.

This changes job-translation.md D4, where I dropped the "Translating…" note on 2026-11-10
because it needed a second, HTMX-loaded request. Its "Revisit when users notice the wait"
has come: I noticed the wait while recording the defense demo.

Three iterations in one branch and one PR (D9):

1. The job page: the description (`description_for()`).
2. The employer's job page: the application messages (`messages_for()`).
3. The chat and "Chats": the messages and the previews (`chat_messages_for()`,
   `chat_previews_for()`), next to the 4-second polling.

### Out of scope

- The second request still waits for Claude, and a writer still waits for
  `detect_language()` and the translation for the other side when sending. A real fix is a
  task queue, which needs a worker process that Render's free plan does not have (ADR-0006).
- Translating several texts at once in one Claude call.

## Mockup (docs/mockups/job-detail.png, chat.png)

| Mockup | App | Why |
|---|---|---|
| the translation with "文A Translated from German by AI · Show original" | the same when the translation is cached | — |
| — | the original with "Translating…" for a moment, then the translation | D5 |

## Layers

| Layer | Iteration 1 changes |
|---|---|
| `translations/services.py` | `cached_translations()`: the cache only, never the translator (D2) |
| `jobs/shown_text.py` | the state `pending` (D3); `description_for(..., translate_now=False)` |
| `jobs/views.py` | `?translate=1` sets `translate_now` (D4) |
| `templates/jobs/_job_description.html`, `_translation_label.html` | the pending card loads itself with HTMX (D1, D5, D6) |

## Iteration 1: the job page

### Requirements

R1. `translations.services.cached_translations(texts, target_lang) -> {text: Translated}`:
    the cached translations of `texts`, in one query, never calling the translator. A text
    without a cached translation is not in the result. An empty text is in it as itself,
    `ok` true, and an unknown `target_lang` raises `ValueError`, as in `translate()`.
    `translate_many()` takes its cached part from it (D2). Changed in iteration 3:
    `translate_many()` had no caller left and was removed (D16).
R2. `shown_text()`: `translated()` may return `None`, meaning "not in the cache, and the
    translator may not be asked here"; the rule then gives the original with the state
    `pending` (D3). The states `own`, `same` and `original` come first, as now, and never
    become `pending`.
R3. `description_for(job, reader_lang, *, is_owner, show_original=False,
    translate_now=False)`: with `translate_now` false the translation comes only from
    `cached_translations()`, so a missing one is `pending`; with `translate_now` true it
    comes from `translate()`, as before #171, so the answer is never `pending`.
R4. `JobDetailView` passes `translate_now="translate" in request.GET` (D4). `?original=1`
    wins over it: the original, no translator call.
R5. A `pending` description card shows the original text and, under it, the line
    "Translating…" with daisyUI's small loading dots (D5). The card carries
    `hx-get="<page>?translate=1" hx-trigger="load" hx-select="#description"
    hx-swap="outerHTML"` and `aria-busy="true"`: HTMX fetches the page with the flag and
    puts its description card in place of this one (D1, D6). Only the `pending` card has
    `hx-trigger="load"`.
R6. Without JavaScript the `pending` line also has a `<noscript>` link "Show translation"
    to `<page>?translate=1` (D7).
R7. "Show translation" in the `original` state links to `<page>?translate=1` (D8), so it
    shows the translation in one request, also when it is not cached.
R8. "Translating…" is translated into the 6 languages of `locale/`.

### Acceptance criteria (→ tests)

Unit:

- AC1. `cached_translations()` gives the cached texts, leaves out the others, and never
  calls the translator.
- AC2. `cached_translations()` makes one query for any number of texts; an empty list
  makes none.
- AC3. `cached_translations()`: an empty text is itself with `ok` true; an unknown
  language raises `ValueError`.
- AC4. `shown_text()` with `translated` returning `None` gives the original, state
  `pending`; the author, the same language and "Show original" stay `own`, `same`,
  `original`.
- AC5. `description_for()` without `translate_now`: not cached → `pending`, no translator
  call; cached → `translated`.
- AC6. `description_for(translate_now=True)`: not cached → `translated` through the
  translator; a failure → `unavailable`.

Integration (Django test client):

- AC7. The job page with nothing cached: no translator call; the original, "Translating…",
  `hx-get` to `?translate=1`, `hx-trigger="load"` and `aria-busy="true"` in the card.
- AC8. `?translate=1`: the translation and its label, no "Translating…", no
  `hx-trigger="load"` (the page cannot load itself again).
- AC9. A cached translation: translated in the first response, no "Translating…".
- AC10. `?translate=1` with a failing translator: the original and "Translation is not
  available right now.".
- AC11. The `pending` card has the `<noscript>` link to `?translate=1`.
- AC12. The owner and a reader in the description's language: no "Translating…".
- AC13. `?original=1` with nothing cached: the original and "Show translation" linking to
  `?translate=1`, no translator call.
- AC14. The query count test of the translated job page still passes (4 queries).

E2E is not in this ticket (CLAUDE.md, testing level 4); the manual check in a browser goes
into the PR's "How to test".

## Iteration 2: the employer's job page

An application message is translated for the employer when it is sent (application-
translation.md D1), so a message is pending mostly after the employer changes the site
language. Unlike the description, a page may hold several pending messages at once.

### Requirements

R9. `messages_for(applications, reader_lang, *, original_id=None, translate_id=None)`:
    the cached translations of all messages come from `cached_translations()` in one
    query; a missing one is `pending`. Only the application whose pk is `translate_id`
    goes through `translate()`, so its message is never `pending` (D10, D12).
R10. `JobDetailView` passes `translate_id` from `?translate=<id>`, read like
     `?original=<id>`: anything that is not a number is ignored, and an id of another
     job's application matches nothing on the page (D11).
R11. A `pending` message block `#message-<id>` carries `hx-get="<page>?translate=<id>"
    hx-trigger="load" hx-select="#message-<id>" hx-swap="outerHTML"` and
    `aria-busy="true"`, and shows the original with the line of R5.
R12. The `<noscript>` link and "Show translation" of a message go to
    `<page>?translate=<id>#application-<id>`; HTMX's `hx-get` gets the URL without the
    anchor, as for "Show original" (application-translation.md R15).

### Acceptance criteria (→ tests)

Unit:

- AC15. `messages_for()` without `translate_id`: a message not cached is `pending`, a
  cached one `translated`; no translator call.
- AC16. `messages_for(translate_id=<id>)`: that message is translated by the translator;
  another message not cached stays `pending`; one translator call.

Integration (Django test client):

- AC17. The employer's page with a message not cached: no translator call; the original,
  "Translating…", and in `#message-<id>` the HTMX attributes of R11.
- AC18. `?translate=<id>`: that message translated with its label and without
  `hx-trigger="load"` in its block; one translator call; a second message not cached is
  still pending.
- AC19. `?translate=abc` and `?translate=<another job's application id>`: status 200,
  the page as without it, no translator call.
- AC20. The pending block's `<noscript>` link, and "Show translation" after
  `?original=<id>`, go to `?translate=<id>#application-<id>`.
- AC21. The test "queries do not grow with translated messages" still passes, and a page
  with three pending messages makes as many queries as with one.

## Iteration 3: the chat and "Chats"

A chat message is translated into the other person's language when it is sent
(chat-translation.md D1), so a message or a preview is pending mostly after the reader
changes the site language. The open chat asks every 4 seconds with `?after=<last id>` and,
when something is new, replaces the whole list `#chat-messages` (chat.md R13).

### Requirements

R13. `chat_messages_for(messages, reader, reader_lang, *, original_id=None,
     translate_id=None)`: as `messages_for()` (R9): all cached translations in one query,
     a missing one `pending`, only the message whose pk is `translate_id` through
     `translate()`.
R14. The chat page passes `translate_id` from `?translate=<id>` (`query_id()`, R10). A
     request with `?translate=` and without `?after=` gets the whole page, as before.
R15. The other person's `pending` message `#message-<id>` carries `hx-get="<chat>?translate=
     <id>" hx-trigger="load" hx-select="#message-<id>" hx-swap="outerHTML"` and
     `aria-busy="true"`, and shows the original with the line of R5 in its footer. The
     `<noscript>` link and "Show translation" go to `<chat>?translate=<id>#message-<id>`.
R16. The poll is not changed (D13): a list it brings replaces the old one, loading blocks
     too; a message whose translation is cached by then comes translated, one still
     missing is `pending` again and loads once more.
R17. `chat_previews_for(chats, reader, reader_lang, *, translate_id=None)`: the previews
     from the cache in one query; a missing one `pending`; only the row whose application
     pk is `translate_id` through `translate()`. "Chats" passes `translate_id` from
     `?translate=<id>`.
R18. A `pending` preview `#preview-<application id>` shows the original, cut as now, with
     no line (D14), and carries `hx-get="<Chats>?translate=<application id>"
     hx-trigger="load" hx-select="#preview-<application id>" hx-swap="outerHTML"` and
     `aria-busy="true"`. It has no `<noscript>` link (D15).

### Acceptance criteria (→ tests)

Unit:

- AC22. `chat_messages_for()` without `translate_id`: the other person's message not
  cached is `pending`, a cached one `translated`, the reader's own `own`; no translator
  call.
- AC23. `chat_messages_for(translate_id=<id>)`: that message translated by the
  translator; another one not cached stays `pending`; one call.
- AC24. `chat_previews_for()` without `translate_id`: a preview not cached is `pending`;
  with `translate_id`, that row is translated; one call at most.

Integration (Django test client):

- AC25. The chat with a message not cached: no translator call; the original,
  "Translating…", and in `#message-<id>` the HTMX attributes of R15.
- AC26. `?translate=<id>`: that message translated with its label, its block without
  `hx-trigger="load"`; one call.
- AC27. `?translate=abc` and an id of another chat's message: status 200, no call.
- AC28. The `<noscript>` link and "Show translation" after `?original=<id>` go to
  `?translate=<id>#message-<id>`.
- AC29. A poll with `?after=<id>` that brings a new message draws a message still not
  cached as `pending` again, with its loading attributes (R16).
- AC30. "Chats" with a preview not cached: no call; the original in `#preview-<id>` with
  the HTMX attributes of R18; `?translate=<id>` gives that row translated, one call.
- AC31. The query count tests of the chat and of "Chats" still pass, and pending
  messages or previews add no query each.

## Decisions

D1. **The pending card loads the same page with a flag, `?translate=1`, and takes its card
    with `hx-select`** (mine, 2026-12-07; option A; criteria: simple code and usability
    before speed). The same way as "Show original" (job-translation.md D6): no new URL or
    view, so the view's access rules (ADR-0007) are not repeated, and without JavaScript
    the flag is an ordinary link. Rejected: a small view per place returning only the
    block (B: three new entry points to protect and test, and a bare fragment without
    JavaScript). Cost: the second request renders the whole page to swap one card, once
    per text and language. **Revisit when** the second request's page queries matter more
    than the wait for Claude.
D2. **A separate `cached_translations()` reads only the cache** (Claude's default,
    accepted): the page's "never calls the translator" is then visible in the code, not a
    flag deep in `translate()`. `translate_many()` uses it for its cached part, so there
    is one cache lookup in the code. Changed by D16.
D3. **A new state `pending` in the one rule, `shown_text()`** (Claude's default, accepted;
    ADR-0005): the template still branches only on `shown.state`. `translated()`
    returning `None` says "not asked", so the rule stays one function for all three
    places.
D4. **The flag is `?translate=1`** (Claude's default, accepted), next to `?original=1`.
    Iteration 2 may need `?translate=<id>`, one text per request, so that several pending
    messages do not each translate all of them; decided there.
D5. **While loading: the original and "Translating…" with small loading dots**
    (Claude's default, accepted; not in the mockup). The reader has something to read at
    once, usually the German original, and sees that a translation is coming. Rejected:
    an empty card with a spinner (nothing to read for up to 20 seconds).
D6. **Only the `pending` card loads itself; the flagged answer is never `pending`**
    (Claude's default, accepted): `translate_now` gives `translated` or `unavailable`, so
    the card cannot ask again and again.
D7. **Without JavaScript, a `<noscript>` link "Show translation"** (Claude's default,
    accepted): the text of the existing toggle, no new string; one click translates it.
D8. **"Show translation" goes to `?translate=1`** (Claude's default, accepted): after
    "Show original" the reader asked for the translation, so it comes in one request, not
    a `pending` card and a second one.
D9. **Three iterations, one per place** (Claude's default, accepted): the job page builds
    the way of loading; the employer's page adds several texts on one page; the chat adds
    the polling.
D10. **Each pending message loads only itself, with `?translate=<id>`** (mine, 2026-12-07;
     option A; criteria as in D1: simple code and usability before speed). Each block
     sends its own request, so the messages are translated side by side and each appears
     as soon as it is ready; the same shape as `?original=<id>`. Rejected: one block for
     the whole list with `?translate=1` (B: one request, but its texts are translated one
     after another, and all wait for the slowest: 5 messages, 5–10 seconds); `?translate=1`
     in every block (each request would translate all of them: 5 × 5 calls). Cost: one
     page render per pending message.
D11. **The same parameter name as the description, `?translate`** (Claude's default,
     accepted), as `?original` already is: the owner reads their own description, never
     translated, and only the owner sees the applications, so on one page the flag means
     one of the two.
D12. **The flagged answer translates only its message** (Claude's default, accepted): the
     others in that answer stay `pending`, but `hx-select` takes only `#message-<id>`, so
     no block is replaced by a pending one, and no call is made twice.
D13. **The chat's poll is not coordinated with the loading blocks** (mine, 2026-12-08;
     option B; criteria as in D1). When a new message arrives while a translation is
     still loading, the poll replaces the list: the loading block goes, and in the new list
     the message is `pending` again and asks once more, so Claude may be called twice for
     one text (about $0.0001). The reader always gets the translation. It happens only
     after a change of the site language, and only within the 1–2 seconds of a load.
     Rejected: pausing the poll while translations load with HTMX's `hx-sync` (A: the
     loads queue up, so after a language change 10 messages take about 15 s instead of 2,
     a mechanism hard to explain, and a gap left when a poll is already on its way);
     leaving the chat translated inside the request (C: after a language change a chat
     of 20 messages waits 20 × 1–2 s, near Render's timeout). Changes the issue's "Done
     when…": the poll never removes a translation that has loaded, and may ask again for
     one still loading. **Revisit when** the chat moves to WebSockets (#54).
D14. **A pending preview shows the original without "Translating…"** (Claude's default,
     accepted): a row has no label (chat-translation.md D12), and a 60-character line has
     no room for one; the translation replaces the original when it comes.
D15. **A pending preview has no `<noscript>` link** (Claude's default, accepted): the row
     is already a link to the chat, where the message has one (R15), and a link inside
     the row's `<a>` would not be valid HTML.
D16. **`translate_many()` is removed** (Claude's default, accepted 2026-12-08): after
     iteration 3 every page reads the cache with `cached_translations()` and translates one
     text per HTMX request, so it had no caller; its tests went with it, and
     `cached_translations()` has tests of its own (AC1–AC3).

## Known limitations (→ docs/SECURITY.md)

- A crawler following `?translate=1` makes the same calls a reader in that language would
  make; the daily limit of ai-translation.md (#34 D17) still caps them.
