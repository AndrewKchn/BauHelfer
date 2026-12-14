# BauHelfer

[![CI](https://github.com/AndrewKchn/BauHelfer/actions/workflows/ci.yml/badge.svg)](https://github.com/AndrewKchn/BauHelfer/actions/workflows/ci.yml)

## What this is

A job board for short construction jobs in Munich: a window fitter or plasterer who needs one or
two extra hands for a day posts a job, labourers and small crews apply, and once a worker is
accepted both sides see each other's phone, can chat and rate each other afterwards. Job
descriptions and messages are translated by AI (Claude), so the two sides need no common
language; the site itself is in German, English, Russian, Ukrainian, Polish, Romanian and
Turkish.

**Live:** https://bauhelfer.onrender.com (free hosting: the first visit after a quiet period can
take up to a minute while the server wakes up)

Final project for the course "Coding with AI: Real-World Development Workflows" at
[ReDI School of Digital Integration](https://www.redi-school.org/), Munich.

## Before you start

You need [git](https://git-scm.com/), [uv](https://docs.astral.sh/uv/) (it installs Python 3.12
for you) and [Docker](https://docs.docker.com/get-docker/).

**No account and no API key are needed locally.** Translations come from a fake translator
(it writes `[de] ` in front of the original text), emails are printed in the terminal where the
server runs, and photos are saved on disk under `media/`. The real services (Claude, Brevo,
Supabase) are used only in production.

## How to run it

1. Clone the repository:
   ```bash
   git clone https://github.com/AndrewKchn/BauHelfer.git
   cd BauHelfer
   ```
2. Install the dependencies:
   ```bash
   uv sync
   ```
3. Create your settings file and put a new secret key into `SECRET_KEY`:
   ```bash
   cp .env.example .env
   uv run python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
   ```
4. Start PostgreSQL in Docker:
   ```bash
   docker compose up -d
   ```
5. Create the database tables:
   ```bash
   uv run python manage.py migrate
   ```
6. Build the CSS (Tailwind CLI, no Node.js needed; the first run downloads it):
   ```bash
   export TAILWINDCSS_VERSION=v4.3.3   # the version CI and Render use
   uv run tailwindcss -i tailwind/input.css -o static/css/app.css --minify
   ```
   `static/css/app.css` is not in git. While you change templates, keep it up to date in a
   second terminal: `uv run tailwindcss -i tailwind/input.css -o static/css/app.css --watch`.
7. Optional, so the site looks in use: fill it with demo data. 3 employers and 5 workers on
   `@demo.example` (no email ever reaches them), 8 open jobs with photos, 3 done jobs with
   reviews. It asks for one password for all demo accounts and prints their logins at the end;
   running it again resets them.
   ```bash
   uv run python manage.py seed_demo
   ```
8. Start the development server and open http://127.0.0.1:8000:
   ```bash
   uv run python manage.py runserver
   ```

### Optional: an admin account

- For http://127.0.0.1:8000/admin/:
  ```bash
  uv run python manage.py createsuperuser
  ```
  It asks for an **email** (you log in with it, there is no username) and a **password** twice;
  the password is not shown while you type. For a simple password Django asks
  `Bypass password validation and create user anyway? [y/N]`: answer `y` for local
  development.

## How to know it worked

- http://127.0.0.1:8000 shows **"Jobs in Munich"** with a count, the job filters and a language
  switcher. The page is in your browser's language if it is one of the seven. On an empty
  database it says "0 open"; after `seed_demo`, "8 open", with drawn photos on the cards.
- **Ratings** (with the demo data): the employer card on a job page shows stars from the done
  jobs. Log in as an employer with one of the printed logins and open a done job under
  "My jobs": its workers' names lead to their pages with their ratings.
- **Register** (top right): the confirmation email appears in the terminal where
  `runserver` runs. Open the link from it and press **Confirm email**; the site then asks whether
  you need workers or look for work, and shows the profile form for that role.
- **Translation:** with the demo data, open a job written in another language than yours. Its
  description starts with `[xx] `, where `xx` is your language code (`[en] `, `[de] `…): that is
  the fake translator at work.

The whole path, employer and worker on two phones, step by step:
[docs/SCENARIO.md](docs/SCENARIO.md).

## Where the decisions live

- [Architecture decision records](docs/adr/README.md): the 8 decisions that are hard to undo,
  e.g. Django templates instead of a separate frontend, no background jobs, EU hosting on free
  plans
- [Architecture](docs/ARCHITECTURE.md): diagrams of the services, the apps, one request and the
  data model
- [Specs](docs/specs/): every decision of a complex ticket, made before its tests, with who
  decided and when to revisit it
- [Plan](docs/PLAN.md): the stack, the data model and the milestones
- [UI mockups](docs/mockups/README.md): the planned phone screens next to the built ones

## How the work is organised

- [Project board](https://github.com/users/AndrewKchn/projects/1): one sprint per milestone,
  what is in progress now; every change is an [issue](https://github.com/AndrewKchn/BauHelfer/issues)
  and a pull request
- [CLAUDE.md](CLAUDE.md): the rules for working with the AI assistant, from the ticket workflow
  (spec → failing tests → code) to commit messages
- [AI log](docs/AI_LOG.md): how AI was used in every ticket, and which suggestions I changed or
  rejected
- [Testing](docs/TESTING.md) and the [test report](https://andrewkchn.github.io/BauHelfer/):
  test levels, what CI checks, every test grouped by its issue

## What it does

- **Employers** post a job: type of work, date, district, number of workers, hourly rate (never
  below the German minimum wage), up to 5 photos.
- **Workers and crews** browse and filter the jobs and apply with a short message.
- **Employers** accept or reject; once accepted, both sides see the exact address and each
  other's phone and can chat.
- **After the job** both sides rate each other; the ratings show on worker and employer
  profiles.
- Emails tell each side when something happens (new application, decision, job done).

## Stack

- Python 3.12, Django 5
- Django templates, HTMX 2, Tailwind CSS 4 + daisyUI 5 (built with the standalone Tailwind CLI)
  — daisyUI and HTMX are kept in the repo as downloaded files (`tailwind/daisyui.mjs`,
  `tailwind/daisyui-theme.mjs`, `static/js/htmx.min.js`), so no Node.js and no CDN are needed
- PostgreSQL
- Claude API for translation
- Brevo for email (through `django-anymail`); locally emails are printed to the console
- pytest-django, Playwright, ruff, GitHub Actions, Allure Report (tests grouped by level and
  story)
- Hosting: Render (Frankfurt), database and photos on Supabase (Frankfurt), both on free plans

Why each part was chosen: [Plan → Stack](docs/PLAN.md#stack) and the [ADRs](docs/adr/README.md).

## Images and icons

The logo, the worker drawing and the landing page photo are my own, generated with Google
Gemini. Icons: [Tabler Icons](https://tabler.io/icons) (MIT); map markers:
[Leaflet](https://leafletjs.com) (BSD-2-Clause); each licence lies next to its files.

## Tests

```bash
sudo apt install gettext             # once per machine, for the translation tests (macOS: brew install gettext)
uv run playwright install chromium   # once per clone: browser for the E2E tests
uv run pytest                        # all tests, E2E included
```

Test levels, more commands, what CI checks and how to build the test report locally:
[docs/TESTING.md](docs/TESTING.md). The latest report: https://andrewkchn.github.io/BauHelfer/.

## Security

What is protected and how, the known limitations and how to report a vulnerability:
[docs/SECURITY.md](docs/SECURITY.md).

## What it does not do yet

Planned in [M7](https://github.com/AndrewKchn/BauHelfer/milestone/7), but not built: I put the
time into the defense instead.

- a map of the jobs and a "near me" filter (#41, #42)
- deleting one's account and downloading one's data, as the GDPR asks (#44)
- moderation: blocking a user, removing a job (#45)
- limiting login attempts against password guessing (#91)

Polish planned in [M8](https://github.com/AndrewKchn/BauHelfer/milestone/8), also left for
later: a mobile and accessibility check (#48), own 404 and 500 pages (#132), a clearer test
report (#121), tidier test comments (#133).

Ideas for later, in [Stretch](https://github.com/AndrewKchn/BauHelfer/milestone/9):

- an own domain instead of `bauhelfer.onrender.com` (the domain itself costs money)
- Impressum and privacy policy pages (#43); until then the footer says the site holds test data
  only
- a real-time chat (#54; today the chat asks for new messages every 4 seconds) and crews with
  their own members (#52; today a crew is one account with a team size)

What is protected, how, and the known weak spots:
[docs/SECURITY.md → Known limitations](docs/SECURITY.md#known-limitations).

## Status

Done: M1 (foundation and first deploy), M2 (accounts and profiles), M3 (jobs), M4
(applications, contacts after acceptance, email notifications), M5 (the site in 7 languages,
job descriptions and application messages translated by AI), M6 (chat with AI translation,
marking a job done, reviews and ratings). M8 (production and defense) is in its last tickets:
demo data, demo readiness and the manual scenario are done, these docs are being finished, the
presentation is next. M7 (map, GDPR, moderation, login limits) was not built: I put the time
into the defense on 1 December 2026 instead; see
[What it does not do yet](#what-it-does-not-do-yet).
