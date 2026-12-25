# Plan: BauHelfer — ReDi School final project

## Context

Munich has a lot of construction sites. Specialists (window fitters, plasterers, etc.) often need
general labourers for a day or two: clearing debris, demolition, carrying materials. **BauHelfer** is a
web app where an employer posts a job and individual workers or small crews apply.

This is the final project for the course "Development with AI": Claude writes the code, the student
reviews it, makes the decisions and defends the project. Timeline: 2 months, full-time
(≈ 5 Oct – 1 Dec 2026). The school has no stack requirements. The student is new to Django, so Claude
explains each part as it is built, and key decisions are recorded in `docs/AI_LOG.md`.

The repository, labels, milestones, issues and project board are set up; application code is
written issue by issue.

The project was defended on 1 Dec 2026. After the defense the goal is learning and a portfolio,
portfolio first: M7 and M8 were finished by 20 Dec, M9 and M10 follow.

## Stack

The decisions here that are hard to undo have a short record each in [`docs/adr/`](adr/README.md);
the table links to them.

| Part | Choice | Why |
|---|---|---|
| Backend | **Python 3.12 + Django 5** | Built-in auth, form validation, ORM, migrations, admin and i18n — everything BauHelfer needs. Fastest path to a working result |
| Frontend | **Django templates + HTMX 2 + Tailwind CSS 4 + daisyUI 5** | The whole project stays in Python with minimal JavaScript; Tailwind is built by the standalone CLI, no Node.js, no CDN; daisyUI chosen in #3 → [ADR-0001](adr/0001-django-templates-and-htmx.md) |
| Database | **PostgreSQL**: Docker locally, **Supabase** (Frankfurt, free plan) in production | Django standard, same engine everywhere. Supabase instead of a Render database: Render's free database expires after 30 days, Supabase's does not (it pauses after 7 days without activity). Only plain PostgreSQL is used, via the Session pooler; Data API off, RLS on → [ADR-0003](adr/0003-eu-hosting-on-free-plans.md) |
| Text translation | **Claude API** (`claude-haiku-5-5`, #31) through the official `anthropic` library | Handles construction slang and context; DeepL and Gemini rejected in #31 → [ADR-0004](adr/0004-claude-translation-with-hashed-cache.md), [ADR-0005](adr/0005-one-rule-for-shown-text.md) |
| Map | **Leaflet 1.9.4** (served from `static/leaflet/`, no CDN) + **OpenStreetMap tiles**, no geocoding (#41, #42) | Free, no API keys. A job's point is the centre of its place: 69 fixed points from OpenStreetMap boundaries in `apps/jobs/places.py`, so no address leaves the site (`docs/specs/job-places.md` D1). Specs: `docs/specs/job-places.md`, `docs/specs/job-map.md` |
| Job photos | **Supabase Storage** (the same project as the database, Frankfurt) via `django-storages` S3 + `boto3`; **Pillow** for validation, resizing and EXIF stripping | The Render disk is wiped on every deploy. Decided in #64: Cloudflare R2 rejected, it needs a payment card even on the free tier. The database stores only paths, so moving later means new env values and copying the files. Production needs six env variables (`MEDIA_S3_*`, `MEDIA_PUBLIC_URL`) and does not start without them; the app stays stateless (can run several instances) |
| Email | **Brevo** (France, EU; free plan 300 emails a day, no card) through its HTTP API with `django-anymail` | Decided in #27. Not SMTP: Render's free plan blocks the ports 25, 465 and 587 since 2025-09-26. Without our own domain the sender is the project's Gmail address, shown "via brevosend.com". Locally and in tests the console backend: nothing leaves the computer |
| Chat | HTMX polling every 4 s (#35) | Simpler than WebSockets, enough for the MVP → [ADR-0002](adr/0002-chat-by-polling.md). WebSockets stay a stretch goal (#54) |
| Tests / quality | **pytest-django**, **ruff**, **Allure Report 3** | Decided in #89: an Allure report (GitHub Pages) groups tests by level and by story, with a readable title and steps from each test's docstring, like test cases in Jira. Issue titles come from GitHub at CI time |
| CI | **GitHub Actions**: ruff, pytest, coverage on every PR; required to merge into `main` | |
| Hosting | **Render, Frankfurt region** (web service), **gunicorn**, static files via **WhiteNoise**; `render.yaml` Blueprint | Auto-deploy from `main` after CI is green, data stays in the EU (GDPR). Free plans only, also for the defense — a learning project. The server sleeps after 15 min without traffic (first request then takes up to a minute) → [ADR-0003](adr/0003-eu-hosting-on-free-plans.md), [ADR-0006](adr/0006-no-background-jobs.md) |

**Deploy from week one:** after M1 the project has a live version, and every merge to `main` that changes the site updates it
(merges that change only docs, tests or CI files are skipped, #85).

## Data model (core)

- **User** (custom): email, name, phone (optional; `+` and a country code or `0` and a German
  area code, 10–15 digits, stored as entered, #109), `role` = employer | worker,
  `preferred_language`, `work_permit_confirmed_at` (when the worker confirmed "I am allowed to
  work in Germany"; empty = not confirmed, #13), `email_notifications` (one switch for the
  notification emails, default on, #27), `email_verified_at` (empty = not confirmed: no email
  goes there, #27; filled by the confirmation link, #81), `verification_sent_at` (when the
  last confirmation link went out, #81), `blocked_at`, `blocked_reason`, `blocked_note` (a
  block by a moderator: when, the reason the user reads, a note only moderators see, #45).
- **SiteSettings** (#81): one row with `email_verification_required` (default on), changed in
  Django admin by superusers only, e.g. off for the defense demo.
- **WorkerProfile**: `team_size` 1–10 (1 = individual, >1 = crew), skills (demolition, cleanup,
  carrying…) and languages from fixed lists, `legal_status` = Gewerbe | Minijob | employed. No
  district: no feature needs it (GDPR data minimisation, #11).
- **EmployerProfile**: `company_name` (optional: a private person has none), `trades` — one or
  more from a fixed list, incl. "private person" and "other" (#12). The contact person is
  `User.name`.
- **Job** (#15, `docs/specs/job.md`): employer, job type (the worker `Skill` list), description
  (≤ 1000 characters, #34), `original_language` (found by Claude when a new or changed
  description is saved; empty = a language not among our 7, translated for every reader, #32),
  address, `place` (the 25 Stadtbezirke, 44 towns of the Munich region and "Munich area
  (outside the city)", #41; no coordinates: `Job.map_point` gives the centre of the place,
  `docs/specs/job-places.md` D7), `date` + `start_time` + `hours` 1–10
  (§ 3 ArbZG), `workers_needed` 1–10, `hourly_rate` in € (at least the minimum wage of the
  job's date, `settings.MINIMUM_WAGES`, #16), status open | filled | done | cancelled |
  removed (#45), `removed_reason`, `removed_at` (a moderator's removal, #45), `created_at`.
- **JobPhoto** (#64): job, `image` (max 1600 px, EXIF removed), `thumbnail` (300 × 300, for the
  job list), uploaded_at; random file names, up to 5 per job.
- **Application** (#22, `docs/specs/application.md`): job, worker, message (optional,
  ≤ 500 characters), `workers_offered` (1 to the smaller of the team size and the workers
  needed), `workers_accepted` (how many of the crew were taken, #24), status pending |
  accepted | rejected | closed ("Job filled", #24) | cancelled (#24) | withdrawn (#26),
  `original_language` of the message (found by Claude when it is sent; if Claude cannot tell,
  the worker's site language, #33), `created_at`; one per worker and job.
- **Translation** (#31, `docs/specs/ai-translation.md`): translation cache, SHA-256 of the
  source text + language → translated text; the source text itself is not stored. Rows are
  deleted by `forget(text)` when their job or application is deleted or the description
  changes (#32, #33).
- **Message** (#35, `docs/specs/chat.md`): application, sender, text (≤ 1000 characters),
  `original_language` (#36), `created_at`, `read_at` (when the other person read it); written
  only while the application shows contacts, deleted with the application.
- **Review** (#38, `docs/specs/reviews.md`): application, author, rating 1–5 + optional
  positive tags from a fixed list, no text (D2); one per side, within 14 days of the job's
  `done_at` (#37); hidden until the other side rates or the 14 days are over; `removed_at`
  (hidden by a moderator; the row stays, so its author cannot rate again, #45).
- **Appeal** (#45, `docs/specs/moderation.md` D16–D26): user, job (empty for a block), text
  (≤ 2000 characters), `sent_at`, decision accepted | rejected, answer (the user reads it),
  `decided_at`, `decided_by`; one per block or removal.

In the MVP a crew is a single account with a `team_size` field; full crews with members are a stretch goal.

## Project structure (planned)

```
BauHelfer/
├── config/            # Django settings
├── accounts/          # User, profiles, registration
├── jobs/              # Job, Application; shown_text.py: who sees a translation (#33)
├── chat/              # Message; context processor for the unread badge (#35)
├── reviews/           # Review
├── translations/      # Claude API service + cache: translate, translate_many, forget
├── templates/  static/  locale/
├── tests/  tests/e2e/ # checks that belong to no app; Playwright flows
├── docs/PLAN.md  docs/AI_LOG.md  docs/SECURITY.md  docs/TESTING.md
├── docs/specs/        # specs for complex tickets, decided before the failing tests
├── docs/mockups/      # planned phone screens (#122) + built/ screenshots of the real app
├── CLAUDE.md  .claude/skills/   # instructions and the /ai-log, /sprint-docs skills
├── docker-compose.yml  pyproject.toml  render.yaml  .github/workflows/ci.yml
```

## Labels

`backend`, `frontend`, `database`, `i18n`, `ai`, `legal`, `devops`, `testing`, `docs`, `stretch`
(+ default `bug` and `enhancement`; other default labels are removed).

## Milestones and issues (112)

Each issue has a **Description** and a **Done when…** checklist. Numbers are GitHub issue numbers;
the status of each issue lives on the board, not here.

### M1 · Foundation & First Deploy — due 11 Oct
- #1 Set up Django project structure and settings (`backend`)
- #8 Custom User model with role (employer / worker) (`backend`, `database`) — must exist before
  the first `migrate` on PostgreSQL in #2
- #2 PostgreSQL via Docker Compose + env config (`devops`, `database`)
- #4 GitHub Actions CI: ruff, pytest, coverage (`devops`, `testing`) — also makes the CI check
  required in the "Protect main" ruleset
- #5 First deploy to Render (Frankfurt): gunicorn, WhiteNoise, auto-deploy from `main` (`devops`)
- #6 README: project idea, stack, how to run locally, live link (`docs`)
- #7 Start `docs/AI_LOG.md` — log of AI-assisted decisions (`docs`)
- #56 Protect main branch (`devops`)
- #58 Development guardrails: `CLAUDE.md` and `/ai-log` skill (`devops`, `docs`)
- #59 Sync `docs/PLAN.md` with board changes (`docs`)

### M2 · Accounts & Profiles — due 18 Oct
- #3 Base layout template with Tailwind + HTMX, mobile-first (`frontend`)
- #79 Mark downloaded daisyUI and HTMX files as vendored (`docs`)
- #9 Registration, login, logout, password reset (`backend`, `frontend`)
- #10 Role selection and onboarding flow (`frontend`)
- #11 Worker profile: team size, skills, languages, legal status (`backend`, `frontend`)
- #12 Employer profile (`backend`, `frontend`)
- #13 Work-permit confirmation in the worker profile (`legal`)
- #109 Phone number accepts any text (`backend`, `bug`)
- #83 Brand colors and dark mode: own daisyUI theme, light + dark by device setting (`frontend`)
- #103 Header: same dropdown menu on desktop as on phone (`frontend`)
- #85 CI and deploy triggers: fix comment, skip Render deploys for docs-only changes (`devops`)
- #88 Security notes: `docs/SECURITY.md` (`docs`, `legal`)
- #89 Allure test report: tests grouped by story (`testing`, `devops`) — before #10
- #93 Docs sync at the end of each sprint + `/sprint-docs` skill (`devops`, `docs`)
- #14 E2E tests (Playwright) and coverage review for M2 (`testing`)
- #94 Docs sync — M2 (`docs`)

### M3 · Jobs — due 25 Oct
- #113 Theme tests pass only with minified CSS (`testing`, `bug`)
- #15 Job model and migrations (`database`)
- #16 Create / edit / cancel job (employer) (`backend`, `frontend`)
- #64 Job photos: upload up to 5, resize, strip EXIF, Supabase Storage (`backend`,
  `frontend`, `devops`, `legal`) — after #16 and #5
- #17 Minimum-wage validation (13.90 €/h) (`backend`, `legal`) — covered by #16
- #18 Job list with filters: date, job type, district (`frontend`)
- #19 Job detail page (`frontend`)
- #117 `/ai-log`: ask why when every recommendation was accepted (`devops`, `docs`)
- #122 Save the UI mockups in the repo and check them before each spec (`docs`)
- #125 Mark overridden methods with `@override` (`backend`)
- #21 E2E tests (Playwright) and coverage review for M3 (`testing`)
- #95 Docs sync — M3 (`docs`)

### M4 · Applications — due 1 Nov
- #20 Employer dashboard "My jobs" (`frontend`) — moved from M3
- #22 Apply to job (worker) with message and number of workers (`backend`, `frontend`)
- #23 Employer views applications per job (`frontend`)
- #24 Accept / reject application; job becomes "filled" when enough workers (`backend`)
- #25 Reveal contacts to both sides after acceptance (`backend`, `legal`)
- #26 Worker dashboard "My applications" (`frontend`)
- #27 Email notifications: new application, accepted / rejected (`backend`)
- #81 Email verification at signup (`backend`) — after #27, needs real email sending
- #124 Application logging: key events in Render's logs, without personal data (`backend`,
  `devops`)
- #137 Gunicorn access log on Render: decide what request lines show (`backend`, `devops`) —
  before #27
- #135 Django Debug Toolbar for local development (`devops`)
- #28 E2E tests (Playwright) and coverage review for M4 (`testing`)
- #96 Docs sync — M4 (`docs`)

### M5 · Multilingual & AI Translation — due 8 Nov
- #29 Django i18n setup + language switcher (DE, EN, RU, UK, PL, RO, TR) (`i18n`)
- #30 Translate all existing UI strings from M2–M4 (`i18n`)
- #31 Claude API translation service with DB cache (`ai`, `backend`)
- #34 Error handling and cost limits for the AI service + tests with mocked API (`ai`, `testing`)
  — done before the features that use the service (#32, #33, #36)
- #32 Auto-translate job descriptions, "show original" toggle (`ai`, `frontend`)
- #33 Auto-translate application messages (`ai`)
- #97 Docs sync — M5 (`docs`)

### M6 · Chat & Reviews — due 15 Nov
- #35 Chat per accepted application (HTMX polling) (`backend`, `frontend`) — also a "Chats"
  page and the unread count in the menu
- #36 Auto-translation of chat messages (`ai`)
- #37 Mark job as done (`backend`) — also: a filled job can be cancelled, with an email to the
  workers who lose their place
- #38 Reviews and ratings in both directions (`backend`, `frontend`) — also the "Rate the
  employer" email, "Rate the workers" on "My jobs", and a worker lands on "My applications"
  after login
- #39 Show rating on profiles and applications (`frontend`) — also the employer's public page
  with the latest reviews
- #40 E2E tests (Playwright) and coverage review for M6 (`testing`)
- #98 Docs sync — M6 (`docs`)

### M7 · Map, Legal & GDPR — due 20 Dec (moved after the defense)
- #41 Job places: district and town centres, search by postcode (`backend`) — was "Geocode
  job address (Nominatim)"
- #42 Job map with Leaflet + "near me" filter (`frontend`)
- #44 Account deletion and personal-data export (GDPR) (`legal`, `backend`)
- #45 Admin panel for moderation: block user, remove job (`backend`)
- #91 Login rate limiting: slow down password guessing (`backend`, `legal`)
- #179 E2E tests (Playwright) and coverage review for M7 (`testing`)
- #99 Docs sync — M7 (`docs`)

#43 (Impressum, privacy policy, disclaimer) moved to Stretch: the pages add no feature, and
the site is a non-commercial student project with test data only. Instead the footer says so
(#47). A privacy notice is still required before a real launch (GDPR Art. 13).

### M8 · Production & Defense — due 20 Dec (defense on 1 Dec)
- #46 Demo readiness on free plans: wake-up, Supabase not paused, manual backup (`devops`)
- #47 Demo seed data: employers, workers, jobs (`backend`)
- #48 Mobile and accessibility check, fix issues (`frontend`)
- #49 End-to-end manual test scenario, fix bugs (`testing`)
- #50 Final docs: architecture diagram, ADRs, README, AI_LOG summary (`docs`)
- #51 Defense presentation and demo script (`docs`)
- #132 Own 404 and 500 pages on `base.html` (`frontend`)
- #172 Group the Django apps in an `apps/` folder (`backend`)
- #73 Error monitoring on production with Sentry — moved from Stretch
- #84 Logo, icons and images (`frontend`) — moved from Stretch
- #191 Job list on laptops: the map next to the list
- #193 Logo: the hard hat alone, without the sledgehammers (`frontend`)
- #100 Docs sync — M8 (`docs`)

### M9 · Real-time & Sign-in — due 27 Dec
- #54 Real-time chat via WebSockets (Django Channels) — moved from Stretch
- #82 Sign in with Google (`backend`, `legal`) — moved from Stretch; new dependency
- #184 E2E tests (Playwright) and coverage review for M9 (`testing`)
- #185 Docs sync — M9 (`docs`)

### M10 · Portfolio & Employer UX — due 3 Jan
- #183 Portfolio showcase: README with screenshots and GIF, demo login on the live site
  (`frontend`, `docs`)
- #174 My jobs: show the employer what needs their action (`frontend`)
- #165 Chat: a system line when the employer cancels (`backend`, `frontend`) — from #35
  (`docs/specs/chat.md` D2)
- #143 Choose how many workers of a crew to accept (`backend`)
- #114 `/accounts/profile/` redirects to the user's own profile page (`frontend`)
- #192 Editing a job can leave fewer than 0 places: "Needs -1 workers"
- #198 Rate limit by the real client address, not a faked X-Forwarded-For (`backend`) — from
  the manual check of #91
- #186 E2E tests (Playwright) and coverage review for M10 (`testing`)
- #187 Docs sync — M10 (`docs`)

### Stretch (no due date)
- #43 Impressum, privacy policy, platform disclaimer pages (`legal`, `docs`, `stretch`) —
  moved from M7
- #52 Real crews: crew leader invites members (`stretch`)
- #53 Push / browser notifications for nearby jobs (`stretch`)
- #55 Worker availability calendar (`stretch`)
- #74 Staging environment on free plans (`devops`, `stretch`)
- #75 Modern admin theme with django-unfold (`frontend`, `stretch`)
- #115 Let users suggest a missing trade (`backend`, `stretch`)
- #121 Allure report: history between runs, clearer labels and links, tags (`devops`,
  `testing`, `stretch`) — moved from M8
- #133 Test section comments name their spec; one shared `frozen_now` fixture (`testing`,
  `stretch`) — moved from M8
- #157 Keep the application state rules in one place (`can_cancel`, `can_decide`) (`backend`,
  `stretch`)
- #176 Live site without cold starts: another host or a keep-awake that survives Render's stops
- #201 Report button: users report a job, a profile or a chat to the moderators (`backend`,
  `frontend`, `legal`, `stretch`) — idea from #45
- Done in Stretch: #171 Load a missing translation with HTMX after the page, #177 Integration
  tests act through a Visitor instead of the shared test client

## Testing approach

Tests are part of every feature ticket, not separate tickets.

1. **Unit tests first (TDD).** Written before the code, read by the student, committed failing
   ("Add failing tests for …").
2. **Implementation** until the unit tests pass.
3. **Integration tests** with the Django test client (view + form + DB) for the main flow.
4. **E2E tests (Playwright)** once per milestone, in the milestone test tickets #14, #21, #28,
   #40, together with a coverage review.

Where tests live (decided in #14): one app's unit and integration tests in `<app>/tests/`, checks
that belong to no app (settings, layout, theme, deploy) in root `tests/`, Playwright flows in
`tests/e2e/`. Rejected: everything in root `tests/` (every new app would add a folder there) and
`unit/` / `integration/` subfolders (the level is already in the file docstring). Details,
commands and techniques: [`docs/TESTING.md`](TESTING.md).

CI (#4) runs ruff and pytest, fails below 80 % test coverage (lines **and** branches, since #14)
and 80 % docstring coverage, and is required to merge into `main`. #49 is the final manual
end-to-end scenario before the defense.

## Translation approach

Translations are done inside each UI ticket, not in one late batch.

- **From M2:** every UI string is wrapped in translation functions (`{% translate %}`,
  `gettext_lazy`).
- **#29 (M5)** sets up i18n and the language switcher, and adds a test that fails on
  untranslated or fuzzy strings (`tests/unit/project/test_translations.py`). The compiled `.mo` files are in
  git, so Render needs no gettext (`docs/specs/i18n.md` D4).
- **#30** translates all strings written in M2–M4 into the 6 languages besides English, and
  adds a CI step: `makemessages` must change nothing in `locale/` (a string wrapped in the code
  but missing from the `.po` files fails), `msgfmt --check-format` catches broken placeholders
  and `--check-header` missing plural forms (`docs/specs/translations.md` D4, D8, D14).
- **From M5 on:** every UI ticket translates its own strings, the same way as #30: the
  glossary and the polite address in `docs/specs/translations.md` (D5; "Gewerbe", "Minijob"
  and "BauHelfer" stay as they are, D10); RU / UK reviewed by me, DE / PL / RO / TR checked by
  back-translation by an agent that sees only the translations, and I decide each string whose
  meaning changed (D1, D12). Plural strings need all the language's forms: RU / UK / PL have
  4, RO 3 (D14). Known limitation: no native speaker has reviewed DE / PL / RO / TR.
- **Long translations:** a new badge or button label must fit at 360 px in German and
  Romanian, the longest languages; long words may hyphenate (`hyphens-auto`)
  (`docs/specs/translations.md` D15–D17). Since #40 an E2E test opens every page a guest, a
  worker and an employer can open in German at 360 px (`tests/e2e/test_german_fits_a_phone.py`);
  the test was run once locally in Romanian too. Romanian is the tightest in the guest header: "Autentificare"
  and "Înregistrare" end at 354 px, so they fit a phone but not a 360 px window with a classic
  15 px scrollbar. **Revisit when** the header gets another item for guests, a translation of
  "Log in" / "Register" gets longer, or we support phones narrower than 360 px.

User content (job descriptions, application and chat messages) is translated by the Claude API
(#31–#34, #36), not by `.po` files. One rule decides who sees the original and who a
translation, `shown_text()` in `jobs/shown_text.py` (#33): the author and a reader in the
text's language get the original without an API call, everyone else a translation with the
label "Translated by AI" and a "Show original" toggle (`templates/jobs/_translation_label.html`).
Each kind of text has a small wrapper (`description_for`, `messages_for`, and
`chat_messages_for` in `chat/shown_text.py`, #36). The rule stays in `jobs`, which `chat` imports
(`docs/specs/application-translation.md` D5); if a third app needs it, it could move to
`translations/`.
Pages that list many texts use `translate_many()`: the cached translations of all of them in one
query.

## Board and workflow

Board: [BauHelfer](https://github.com/users/AndrewKchn/projects/1), columns Todo / In Progress / Done.

- **Sprints:** Iteration field "Sprint", one iteration per milestone with the same dates. The
  Roadmap view uses it as the timeline. New issues get a Sprint too.
- **Kind:** single-select field for the burn-up charts in Insights, one chart per kind:
  `Feature` (what a user of the app sees), `Infra` (deploy, CI, tests, logging, dev tools),
  `Process` (how we work: CLAUDE.md, skills, AI_LOG, Docs sync, docs, defense). A bug gets the
  kind of what it fixes. Set when the card moves to In Progress, if empty.
- **Size:** single-select field S / M / L, set when an issue is planned (since 2026-12-13); an
  E2E or Docs sync ticket is S.
- **Dependencies:** issues are linked with "blocked by". The filter `-is:blocked` shows what can
  be started now.
- **Ticket workflow** (details in `CLAUDE.md`): branch linked to the issue → In Progress →
  failing tests, code, integration tests as separate commits → AI_LOG entry drafted with
  `/ai-log` as the last commit → PR with `Closes #N` → the student
  merges. Board automation closes the issue and moves it to Done.
- **Docs sync per sprint:** docs are updated once per sprint, not in every ticket. During a
  ticket, ideas, open questions, needed doc changes and security / personal-data changes are
  posted as comments in the sprint's "Docs sync — Mx" issue (#94–#100). That issue is the
  sprint's last ticket: `/sprint-docs` drafts the changes to `docs/PLAN.md`,
  `docs/SECURITY.md`, `docs/TESTING.md`, `docs/mockups/README.md`, the specs and `README.md`. `CLAUDE.md` is the exception — Claude follows it, so it
  is fixed in the ticket that makes it wrong.
- **`main` is protected** (ruleset "Protect main"): changes only through PRs, no force push, no
  deletion, no bypass. Squash merge is disabled — PRs are merged with a merge commit, so the
  separate commits stay in the history. Merged branches are deleted automatically.

## Verification

- `gh label list` — 12 labels; `gh api repos/AndrewKchn/BauHelfer/milestones --jq '.[].title'` — 11 milestones.
- `gh issue list --state all --limit 300 --json number --jq length` → 112; every issue has a
  milestone and a label.
- `gh project item-list 1 --owner AndrewKchn` — all issues are on the board, each non-Stretch
  issue has a Sprint.
- `gh api repos/AndrewKchn/BauHelfer/rules/branches/main --jq '.[].type'` — `deletion`,
  `non_fast_forward`, `pull_request` (+ the required CI check after #4).
- The milestone lists above match the board.
