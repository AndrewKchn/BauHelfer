# ADR-0001: Django templates + HTMX, not a separate frontend

**Status:** Accepted (planning, 2026-09; daisyUI in #3, the HTMX pattern in #32)

## Context
One beginner builds the whole project in about ten weeks. A separate frontend (React, Vue)
means a second language, a JSON API, a build step with Node.js and logins checked in two
places.

## Decision
Every page is rendered by Django on the server. HTMX adds the few interactive parts; Tailwind
CSS + daisyUI style them, built by the standalone CLI, so there is no Node.js. Where a part of a
page changes, the link goes to the same page with a parameter, and HTMX swaps one block of it
(`hx-get` + `hx-select`): no second view, and it works without JavaScript.

HTMX 2.0.10, not the new 4.0: far more docs and examples. daisyUI rather than Flowbite or plain
Tailwind (#3): short classes like `btn` and no JavaScript of its own to clash with HTMX. HTMX
and daisyUI are downloaded files in the repo, not loaded from a CDN, so no visitor's IP goes to
a third party (GDPR).

## Consequences
- One language, one place for every rule; the Django test client tests the pages directly.
- The server renders the whole page to swap one block: more bytes than a JSON answer.
- A rich client (offline use, drag and drop) would need a rewrite.

## Applied in
- [job-list.md D9](../specs/job-list.md): filters are a plain GET form; the page reloads
- [job-translation.md D6](../specs/job-translation.md#decisions): the pattern "same page + `?original=1`, made partial by HTMX"
- [accept-reject.md D3](../specs/accept-reject.md#decisions): plain POST forms for decisions
- [chat.md D11](../specs/chat.md#decisions): the chat uses the same pattern (ADR-0002)
