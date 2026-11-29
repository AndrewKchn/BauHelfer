# ADR-0005: One rule decides who sees a translation

**Status:** Accepted (#33, 2026-11-11; kept in #36)

## Context
Three kinds of text are translated: job descriptions (#32), application messages (#33) and chat
messages (#36). Each time the same questions come back: is the reader the author, is the text
already in the reader's language, did the reader click "Show original"? Written three times, or
in the templates, the copies would drift apart.

## Decision
The translator only translates. One function, `jobs/shown_text.py` → `shown_text()`, decides
what a reader sees, from plain values (reader's language, is the reader the author, the
`?original` parameter). Each kind of text has a thin wrapper around it; the templates only draw
its result.

## Consequences
- One place to change and to test the rule.
- `chat` imports from `jobs`; acceptable, a chat belongs to a job anyway.
- If a third app needs the rule, `shown_text` moves to `translations/`.

## Applied in
- [application-translation.md D5](../specs/application-translation.md#decisions): the rule in `jobs`, without models
- [application-translation.md D6](../specs/application-translation.md#decisions), [chat-translation.md D5](../specs/chat-translation.md#decisions): nobody sees their own text translated
- [chat-translation.md D6](../specs/chat-translation.md#decisions): the chat's own wrapper, the rule stays in `jobs`
- [job-translation.md D7](../specs/job-translation.md#decisions): the owner sees the original
