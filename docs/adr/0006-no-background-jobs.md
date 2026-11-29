# ADR-0006: No background jobs: time-based states are computed on read

**Status:** Accepted (#18, 2026-10; repeated in #25, #26, #38)

## Context
Many states depend on the clock: a job has started, the contacts stop showing the day after the
job, a review becomes visible 14 days after "done". Usually a scheduled task changes such a
status at a set time, and slow work (email, translation) goes to a queue. Render's free plan
has neither a scheduled task nor a worker process (ADR-0003).

## Decision
No cron, no Celery, no queue. A state that depends on time is not stored: a model property
computes it from the current time each time a page asks (`Job.accepts_applications`,
`Application.shows_contacts`, `Review.is_visible`). Emails and translations are made inside the
request that causes them.

## Consequences
- No status is ever "late", and there is no task that could fail unseen.
- Lists filter by time in the query, not by a status column.
- The request waits for an email or a translation; a failed email does not undo the action.

## Applied in
- [job-list.md D2](../specs/job-list.md#decisions), [job-detail.md D2](../specs/job-detail.md#decisions): a started job is filtered, shown as "Past"
- [contacts.md D4](../specs/contacts.md#decisions), [my-applications.md D6](../specs/my-applications.md#decisions): contacts and the "Past" tab
- [reviews.md R6, D3](../specs/reviews.md#requirements): a review is visible after both sides or 14 days
- [notifications.md D10, D11](../specs/notifications.md#decisions), [ai-translation.md D12](../specs/ai-translation.md#decisions): sent in the request, no queue
