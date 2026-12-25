# ADR-0009: One gunicorn worker: the rate limit counters live in its memory

**Status:** Accepted (#91, 2026-12-25)

## Context
The login, email and chat limits of #91 count tries per email, IP and user. The counters must
be shared by every process that answers requests, or each process counts on its own and the
limit multiplies. Django offers a cache in the server's memory (its default, no setup), a cache
table in the database, or Redis; Render's free plan has no Redis, and a new service is a new
dependency.

## Decision
The counters live in Django's default local-memory cache (LocMemCache), and production runs
exactly one gunicorn worker (`--workers=1` in `render.yaml`), so there is one memory and one
set of counters. A test fails if `render.yaml` asks for more workers.

## Consequences
- No table, no settings, no new service; the free plan's 512 MB are enough for one worker.
- A deploy or restart sets every counter to zero: a few more tries for an attacker each week.
- The site cannot scale out as it is: a second worker or a second instance first needs a shared
  cache (`DatabaseCache`, one `createcachetable`), or the limits stop holding.
- One worker answers one request at a time; a slow translation or email makes the next visitor
  wait. Enough for a student project with test data.

## Applied in
- [rate-limits.md D1](../specs/rate-limits.md#decisions): the counter lives in LocMemCache
- `test_render_runs_one_gunicorn_worker` in `tests/unit/project/test_request_logging_setup.py`
- [SECURITY.md → Rate limits](../SECURITY.md#rate-limits-91)
