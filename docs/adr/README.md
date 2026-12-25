# Architecture decision records

The specs in [`docs/specs/`](../specs/) hold about 400 decisions, from the architecture down to
a button colour. These records collect the few that are hard to undo and touch many tickets.
Each one is short and links **down** to the spec decisions that apply it; it does not copy
them. The [Stack table in the plan](../PLAN.md#stack) links here.

A record is never rewritten. When a later decision changes one, a new record is added, and the
old one gets "Status: Superseded by ADR-NNNN", like "Changed by #N" in the specs.

| ADR | Decision | Status |
|---|---|---|
| [0001](0001-django-templates-and-htmx.md) | Django templates + HTMX, not a separate frontend | Accepted |
| [0002](0002-chat-by-polling.md) | The chat asks for new messages every 4 seconds, no WebSockets | Accepted |
| [0003](0003-eu-hosting-on-free-plans.md) | Hosting and services in the EU, on free plans only | Accepted |
| [0004](0004-claude-translation-with-hashed-cache.md) | Claude translates; the cache keeps no source text | Accepted |
| [0005](0005-one-rule-for-shown-text.md) | One rule decides who sees a translation | Accepted |
| [0006](0006-no-background-jobs.md) | No background jobs: time-based states are computed on read | Accepted |
| [0007](0007-404-for-other-peoples-objects.md) | 404, not 403, for other people's objects | Accepted |
| [0008](0008-spec-then-failing-tests.md) | Spec → failing tests → code | Accepted |
| [0009](0009-one-gunicorn-worker.md) | One gunicorn worker: the rate limit counters live in its memory | Accepted |
