# Spec: error monitoring on production with Sentry (#73)

Status: **agreed**. I decided D1, D3, D5, D8 and D10 on 2026-12-25 (my criteria: portfolio
first, free plans only, and for now: see how Sentry works before tuning it). D2, D4, D6, D7
and D9 are Claude's defaults, which I accepted on 2026-12-25, before any tests.

Marks: **(mine, date)** — my decision; **(Claude's default, accepted)** — Claude's default
that I accepted.

## Goal

Since #124 an error on the live site leaves its traceback in Render's logs, but only someone
who opens the logs sees it, and they are kept for 7 days. Sentry receives every error from
the live server, groups the same error into one issue with a counter, emails me about a new
one, and keeps the history. With tracing on it also shows how long each request takes and
where (database, templates, external APIs).

No screen of this ticket is in `docs/mockups/`; the check page of D8 has no template.

### Out of scope

- Sentry's Logs, Profiling (paid after the trial) and Application Metrics products, and its
  browser SDK: errors in our small JavaScript are not reported.
- The GitHub integration ("Connect your code"): skipped during signup, see D1.
- Fixing what tracing finds (slow pages, N+1 queries): new tickets if worth it.

## Sentry account (checked 2026-12-25)

- Organization on the project's Gmail address, data storage location **European Union**
  (Frankfurt; the DSN host is `….ingest.de.sentry.io`). It cannot be changed later.
- No payment card asked. 14 days of unlimited volume, then the free Developer plan:
  5,000 errors and 5M spans a month, 1 user. Profiling is paid after the trial.
- One project `bauhelfer`, platform Django, alert on every new issue.

## Requirements

R1. `sentry-sdk` is a dependency (`pyproject.toml`, `uv.lock`), version 3.x (D4).
R2. `production.py` calls `sentry_sdk.init` with the DSN from the env variable
    `SENTRY_DSN`. The variable is required: without it production does not start (D2).
R3. `base.py` and `local.py` never call `sentry_sdk.init`: local runs, tests and CI send
    nothing.
R4. `init` gets `environment="production"` and `release` = `RENDER_GIT_COMMIT`, the commit
    Render sets for every deploy (empty → no release) (D6).
R5. `init` gets `traces_sample_rate=1.0`: every request is traced (D5).
R6. The SDK's default data collection is kept, no `data_collection` argument (D3).
R7. `render.yaml` lists `SENTRY_DSN` with `sync: false` (a secret, set in the dashboard).
R8. `/sentry-check/` (URL name `sentry_check`) raises `SentryCheckError` (D10) for a
    superuser and answers 404 to everyone else, logged in or not (D8). It exists in every
    settings module, so a test can reach it; only production reports the error.
R9. Every test that loads `production.py` replaces `sentry_sdk.init` with a fake, so no test
    starts the real SDK (D9).

## Decisions

D1. **Sentry's free Developer plan, EU region; GitHub integration skipped** (mine,
    2026-12-25, option A of three: Sentry / nothing, Render logs only / Django's
    `mail_admins` through Brevo). Nothing: no alert, 7 days of logs. `mail_admins`: no new
    dependency, but one email per error without grouping, so one broken page could use up
    Brevo's 300 emails a day and stop the emails to users. The GitHub integration would give
    Sentry access to the repo for links to the code; the traceback already shows the lines.
    Revisit when: the free plan's limits change, or errors pass 5,000 a month.
D2. **`SENTRY_DSN` is required in production** (Claude's default, accepted), as Brevo
    (`notifications.md` D12) and Claude (`ai-translation.md` D11): a forgotten variable stops
    the deploy instead of leaving the site without monitoring that nobody notices.
    Revisit when: Sentry is turned off on purpose.
D3. **The SDK's default data collection is kept for now** (mine, 2026-12-25; Claude
    recommended turning off everything that may hold personal data). I want to see first
    what Sentry shows. With sentry-sdk 3.1.0 the defaults send (read in
    `sentry_sdk/data_collection.py`):

    | Data | Default | For BauHelfer |
    |---|---|---|
    | `user_info` | on | id and email of the logged-in user |
    | `http_bodies` | all | POST bodies, e.g. a chat message text |
    | `stack_frame_variables` | on | values of variables in the traceback |
    | `database_query_data` | on | SQL parameters in breadcrumbs: emails, message texts |
    | `http_headers` | denylist | `X-Forwarded-For` with the visitor's IP is sent |
    | `cookies` | denylist | `sessionid` and `csrftoken` filtered, the rest sent |
    | `url_query_params` | denylist | job filters, including the place searched |
    | `gen_ai` | on | texts sent to Claude for translation |
    | `frame_context_lines` | 5 | lines of our code, no personal data |

    The switch to turn it all off, keeping type, traceback, path, view and our log lines:

    ```python
    sentry_sdk.init(
        dsn=env("SENTRY_DSN"),
        data_collection={
            "user_info": False,
            "cookies": {"mode": "off"},
            "http_headers": {"request": {"mode": "off"}},
            "http_bodies": [],
            "url_query_params": {"mode": "off"},
            "stack_frame_variables": False,
            "database_query_data": False,
            "gen_ai": {"inputs": False, "outputs": False},
        },
    )
    ```

    Even then an exception whose own text holds a value (`ValueError("bad email …")`) sends
    that text; our code does not write such messages.
    Revisit when: before the site's link is shared outside the project (the README
    showcase #183, job applications), or when a real person signs up.
D4. **sentry-sdk 3.x, not 2.x** (Claude's default, accepted): the current major version, the
    one Sentry's docs describe. In 3.x `send_default_pii` and `include_local_variables` are
    gone; `data_collection` replaces them, which changed a "Done when…" item of #73.
D5. **Tracing on, every request** (mine, 2026-12-25): one line, and I want to see where time
    goes on Render's free plan. Our traffic needs a small part of the 5M spans a month, so no
    sampling. Costs a little CPU on the server.
    Revisit when: spans pass half the monthly limit, or the server gets slower.
D6. **`environment` and `release` from Render** (Claude's default, accepted): Sentry shows
    after which deploy an error first appeared, without the GitHub integration.
D7. **`init` only in `production.py`** (Claude's default, accepted), as the request log
    (`request-logging.md` D6): nothing to switch off locally or in CI.
D8. **A permanent `/sentry-check/` for superusers only** (mine, 2026-12-25, option A of
    three). Render's free plan has no shell, so the live check needs a request. Rejected: a
    temporary URL (it must be merged to be deployed, then a second PR removes it) and an
    event sent from the build command (every deploy uses quota, and it checks sending, not
    catching an error in a request). 404 for everyone else, so the page does not exist for
    them. After a change to the Sentry settings I can check again in seconds. The error it
    raises: see D10.
D9. **Tests never start the real SDK** (Claude's default, accepted): `sentry_sdk.init`
    patches Django and logging for the rest of the process, so the fixture that loads
    `production.py` replaces it with a fake that records its arguments.
D10. **The check raises our own `SentryCheckError`, not `ZeroDivisionError`** (mine,
    2026-12-25, my idea after the PR was ready; first built with `1 / 0`). The issue in
    Sentry is titled "SentryCheckError: Test error from /sentry-check/, not a bug", so a
    check is never mistaken for a real bug, nor grouped near a real division by zero. The
    class lives next to the view in `config/views.py`. Not ignored in Sentry: the check
    must still arrive.
    Revisit when: the checks clutter Sentry's issue list (then `ignore_errors` or resolve).

## Known limitations (→ docs/SECURITY.md)

- Sentry receives personal data by default (D3): user email, request bodies, SQL
  parameters, the IP. A third service (EU region) holds error data.
- The DSN only lets someone send events, not read them; a leaked one could use up the
  monthly quota with fake errors.
- A superuser can send errors to Sentry at will through `/sentry-check/` (D8); every call
  counts against the 5,000 a month.
