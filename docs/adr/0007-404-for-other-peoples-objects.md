# ADR-0007: 404, not 403, for other people's objects

**Status:** Accepted (#16, 2026-10)

## Context
A URL holds an object's id (`/jobs/42/edit/`). Anyone can change the number. "403 Forbidden"
says that object 42 exists and belongs to someone else.

## Decision
A view looks objects up only among those the user may see (`get_queryset()` filtered by the
user). Editing or cancelling another employer's job, or opening another person's
application, chat or review, then finds nothing: 404. (The job page itself is public.) A
separate owner check with 403 is not used for objects. A **wrong role** for a whole page (a
worker on an employer page) still gets 403: there is no object to hide.

## Consequences
- An id gives away nothing; the check cannot be forgotten in one view, it is in the query.
- A user with a broken link sees "not found", not "no access".
- Each view needs a test that another user gets 404.

## Applied in
- [job-form.md D2](../specs/job-form.md): another employer's job
- [applications-list.md D4](../specs/applications-list.md#decisions): another employer's worker page
- [chat.md D4](../specs/chat.md#decisions): a chat for anyone but its two people
- [reviews.md D10](../specs/reviews.md#decisions): a review that is not allowed
- Exception: [worker-profile.md D7](../specs/worker-profile.md), [applications-list.md D10](../specs/applications-list.md#decisions): wrong role → 403
