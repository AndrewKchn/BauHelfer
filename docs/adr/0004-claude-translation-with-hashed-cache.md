# ADR-0004: Claude translates; the cache keeps no source text

**Status:** Accepted (#31, #34, 2026-11)

## Context
Employers and workers often share no language. Job descriptions, application messages and chat
messages are full of building-site slang. Every call to a translation API costs money and sends
the text out of the EU.

## Decision
The Claude API (`claude-haiku-5-5`) translates. The translator is a setting, like
`EMAIL_BACKEND`: a fake translator locally and in tests, so nothing leaves the computer.
Translations are cached in the database under the SHA-256 of the text plus the target
language; the source text itself is not stored there. Limits keep the cost down: 1000
characters per text at most (500 for an application message), 300 new translations a day, a spend limit in the Anthropic Console.

## Consequences
- Each text is sent to Claude at most once per language.
- A translation is made inside the request, so the first reader waits (ADR-0006).
- The translation still contains the personal data of the text; it is forgotten when the text
  changes or is deleted.

## Applied in
- [ai-translation.md D1, D5, D6](../specs/ai-translation.md#decisions): Claude, the setting, the SHA-256 key
- [ai-translation.md D3](../specs/ai-translation.md#decisions): `forget(text)` when a text changes or goes
- [ai-translation.md D16, D17, D21](../specs/ai-translation.md#decisions): the limits
- [job-translation.md D10](../specs/job-translation.md#decisions), [chat-translation.md D10](../specs/chat-translation.md#decisions): a failed translation shows the original
