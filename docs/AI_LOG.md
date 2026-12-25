# AI Log

How AI (Claude Code) was used in this project: what was asked, what was decided and why,
what I reviewed, changed or rejected. One entry per ticket (or per session if a ticket takes
several). Entries are drafted with the `/ai-log` skill from the session and then edited by me.

## Summary

73 entries for 64 tickets, from 2 October to 29 November 2026.

**How I worked with AI.** Claude Code wrote most of the code; I decided, reviewed and checked
it. AI read the project rules ([CLAUDE.md](../CLAUDE.md)), the plan and the task board by
itself. Every complex ticket went spec with options → my decision → failing tests → code
([ADR-0008](adr/0008-spec-then-failing-tests.md)), and nothing was committed or pushed without
my "yes".

**Where AI failed most often** (only 8 entries, all early, say "nothing notable"):

- **Tests that passed for the wrong reason** (~22 entries, the biggest group). #137: the log
  format test passed without "ms", because `removesuffix` does nothing when the suffix is
  missing. #35: 15 mutations first survived, e.g. a test looked for `Olga's chat`, which
  Django escapes, so it could never fail.
- **Phone layout that tests cannot see** (~15). #10: the header needed 460 px on a 360 px
  screen. #28: tab tests passed in headless Chromium; I ran them `--headed` and found the bug.
- **Outdated knowledge stated as fact** (~14). #4: `setup-uv@v10` does not exist. #31: DeepL
  Free was suggested from memory; its terms allow keeping the texts and forbid personal data.
- **A rule in the wrong place, a real-life case missed** (~10). #15: one minimum wage without
  a date, so a job in 2027 would pass at the 2026 rate. #32: a job in a language outside our 7
  would stay untranslated.
- **Git and process slips** (~15). #124: undoing a mutation with `git checkout` wiped its own
  uncommitted code. #28: five commits landed on local `main`.
- **Docs not checked against the code** (~10). #98: a second, independent agent found 9 real
  errors in the first one's docs draft. #49: four Russian button labels written from memory.

**How the mistakes were caught:** breaking the code on purpose (mutation check, ~18 entries),
my own question "why?" or "what if?" (~14), my check in the browser or on the phone (~13),
screenshots (~11); CI alone found only 2.

**What I changed or added myself:** rules from real life (#24 "Job filled" instead of
"rejected": nobody refused those workers; #37 a filled job can be cancelled, with an email to
every worker), cost on free plans (#35 an empty 204 instead of the whole page every 4 seconds),
privacy (#11 no home district; #27 emails only to confirmed addresses), the UI after using it
(#23 applications on the job page), and process ideas AI did not suggest: UI mockups in the
repo (#122), a separate reviewer agent that sees only the result (#98).

### Lessons learned

1. **AI only knows what I give it.** The rules, the plan and a task board it reads by itself
   made its work better than any long prompt.
2. **Decide before the code.** A spec with options, then failing tests, then the code. When
   code came first, the decisions were hidden in it.
3. **Don't trust, check.** AI is sure of itself also when it is wrong. My question "why is the
   minimum wage a constant?" found a bug for 2027; mutation checks found tests that tested
   nothing.
4. **Turn repeated work into skills.** `/ai-log` and `/sprint-docs` do the same steps the same
   way every time.
5. **Clear limits.** No commit, push or GitHub post without my "yes": I always know what is in
   `main`.

## Entry format

Since #172 (after the defense, I chose this on 2026-12-08) an entry is short, 3–5 lines:

```markdown
## YYYY-MM-DD · #N Ticket title

**Task:** what was asked, in one line.

**My decisions:** what I chose, changed or rejected and why; my own ideas.

**What went wrong:** what AI got wrong and how it was found ("nothing notable" if nothing).
```

Entries up to #171 use the full format:

```markdown
## YYYY-MM-DD · #N Ticket title

**Task given to AI:** what was asked and what context was given.

**AI helped:** what it generated or explained well.

**AI failed:** wrong code, bad suggestions, failing tests, missed edge cases — and how they were found.

**My part:** suggestions I rejected or changed and why, my own ideas, and how I checked the
result by hand.

**Learned:** what I now understand and can explain.
```

Sessions without a ticket (planning, process) use `Planning:` instead of `#N`. Entries before
#109 use **I overruled:** instead of **My part:**; they stay as they are.

---

## 2026-10-02 · Planning: Project idea

**Task given to AI:** turn the idea into a project description and scope for a 2-month final
project. The idea came from a friend who had this problem himself: construction specialists in
Munich (window fitters, plasterers, etc.) often need general labourers for a day or two and have
no simple way to find them. From the start I wanted the site to work for Russian- and
Ukrainian-speaking workers too, because many of them don't speak German well; I thought this
would be added later.

**AI helped:** described the two user roles (employer, worker) and the core flow: post a job →
workers or small crews apply → employer accepts → chat. Put multilingual support into the plan
as its own milestone (M5): UI in DE, EN, RU, UK, PL, RO, TR and auto-translation of jobs and
messages with the Claude API.

**AI failed:** nothing notable at this stage.

**I overruled:** nothing — the idea, the target users and the need for other languages are mine;
AI structured them into a plan.

**Learned:** how to describe an idea as roles + one main user flow before thinking about code.

## 2026-10-02 · Planning: Stack choice

**Task given to AI:** choose a stack. The school has no stack requirements; I chose Python as the
language. Context given: I am a beginner and don't know Django or frontend.

**AI helped:** compared Django and FastAPI. Explained that Django templates + HTMX let me build
the whole app in one Python project, without a separate frontend (React etc.) and a separate API.
Proposed the rest of the stack: PostgreSQL, Tailwind, Claude API (`claude-haiku-4-5`) for
translations, Leaflet + OpenStreetMap for the map, Render (Frankfurt) for hosting.

**AI failed:** nothing notable at this stage.

**I overruled:** I stopped the plan approval several times to discuss the stack and hosting
first, before any setup was done. I picked Django over FastAPI: I expected I would have to build
backend and frontend separately, and if that can be avoided, it is better to keep things simple
and not create extra complexity for myself.

**Learned:** the difference between a "batteries included" framework (Django: auth, ORM, admin,
forms, i18n built in) and a minimal API framework (FastAPI), and why one project with server
rendered pages is simpler than backend + separate frontend.

## 2026-10-02 · Planning: Project plan & GitHub setup

**Task given to AI:** split the work into milestones and issues and set up GitHub
(see `docs/PLAN.md`).

**AI helped:** wrote the plan: data model, app structure, 8 milestones with weekly due dates +
Stretch, 55 issues with a Description and a "Done when…" checklist. Created the repository,
labels, milestones, issues and the project board with `gh`.

**AI failed:** problems in the plan were found later, while mapping dependencies (see the next
entry).

**I overruled:** nothing yet — I mostly reviewed the backlog and the board.

**Learned:** how a backlog is organised on GitHub: issues, labels, milestones, a project board
with Todo / In Progress / Done.

## 2026-10-02 · Planning: Board & process

**Task given to AI:** make the board usable (sprints, roadmap), review the course grading rubric,
and agree on a workflow for every ticket.

**AI helped:**
- Added an Iteration field "Sprint" matching the milestones, so the Roadmap shows the timeline.
- Reviewed the rubric and suggested that every ticket leaves evidence: tests, an AI_LOG entry,
  an "AI usage" section in the PR.
- Added blocked-by dependencies between issues. While doing this it found problems in its own plan:
  - #2 (PostgreSQL) would run the first `migrate` before the custom User model (#8) exists —
    in Django that is hard to fix later. #8 was moved to M1, and I chose to move #3 to M2 instead.
  - #34 (AI error handling) came after the features that use the AI service → #32, #33, #36 are
    now blocked by #34.
  - Separate "Tests for …" tickets contradicted writing tests as part of each ticket.

**AI failed:** its first instructions for the board view settings were outdated — GitHub had moved
them to the "⚙ View" button. Found because the screens didn't match; fixed with my screenshots.

**I overruled:**
- Testing levels were my idea: unit tests first (committed failing), then the implementation,
  then integration tests; E2E (Playwright) once per milestone. The milestone test tickets
  (#14, #21, #28, #40) were renamed for E2E.
- Translations: AI's plan had one late ticket (#30) for translating the UI. I suggested putting
  translation into each UI ticket instead: strings are wrapped from M2, translated from M5.
- AI_LOG: I asked if I could fill it myself from the session history. We chose a semi-automatic
  `/ai-log` skill (#58): AI drafts, I edit and write the "why". Not fully automatic, because the
  judgment has to be mine.

**Learned:** why the custom User model must exist before the first migration; what TDD is
(failing tests first); how blocked-by dependencies show the real order of work.

## 2026-10-02 · #58 Development guardrails: CLAUDE.md and /ai-log skill

**Task given to AI:** write `CLAUDE.md` (project instructions for Claude Code, under 60 lines)
and an `/ai-log` project skill that drafts AI_LOG entries and the PR "AI usage" section, as
described in #58.

**AI helped:**
- Proposed the structure of `CLAUDE.md`: commands, structure, conventions, testing levels,
  how to work with me, ticket workflow. It moved the ticket workflow from its local memory into
  the repo, so the process is visible to reviewers.
- Designed the skill: it drafts from the current session, the issue and the git diff, leaves
  `TODO` where the reason must come from me, and writes nothing without my confirmation.
- Noticed that pytest-django is installed but not configured, so `uv run pytest` does not run
  yet — this is needed at the start of #8, where the first tests are written.

**AI failed:** it added a "Tests: what is covered, what is not" line to the PR "AI usage"
section, which was not in the issue and is not about AI usage. Found when I read the skill and
asked where the line came from.

**I overruled:**
- Commit order was my addition: tests, then code, then possible fixes, and the AI_LOG entry
  always as a separate last commit. Logging the work with AI is not a feature of the app, so it
  should be kept apart from the code.
- AI suggested moving the tests line into a separate "Testing" section of the PR. I decided
  that test cases don't belong in a PR and had it removed: the PR description should be about
  the feature, tests should live separately.
- I liked the idea of storing test cases somewhere (test names + `docs/TESTING.md`), but
  postponed it — there are no tests yet; it comes back with #8.
- I didn't want to re-read whole files after every AI edit. I chose: AI shows "before → after"
  with links to the changed lines, and I check the diff in VS Code Source Control. I rejected
  approving every single edit — too many clicks.

**Learned:** what CLAUDE.md is and that Claude reads it at the start of every session; how a
project skill in `.claude/skills/` becomes a `/command`.

## 2026-10-02 · Planning: Merge settings

**Task given to AI:** I asked whether we should stop squashing PRs, how the merge commit should
be named, and to delete the branches of merged PRs.

**AI helped:**
- Explained the three merge methods: squash glues all commits of a PR into one; a merge commit
  keeps them and also shows where each ticket starts and ends; rebase keeps them in a straight
  line without showing ticket boundaries.
- Changed the repo settings: squash disabled, branches deleted after merge, merge commit =
  PR title + PR description (so `git log --first-parent` reads as a list of features, and the
  "AI usage" section stays in git history).
- Deleted the branches of merged PRs #57, #60, #61, locally and on GitHub.

**AI failed:** nothing notable — this was still setting up the process.

**I overruled:** not squashing was my idea: I want the AI_LOG commits to stay separate and
remain in the history.

**Learned:** squash vs merge commit vs rebase, and what each one leaves in `main`.

## 2026-10-02 · #56 Protect main branch

**Task given to AI:** protect `main` so that changes get in only through pull requests.

**AI helped:**
- Noticed that #56 was blocked by #4 (CI does not exist yet) and proposed to protect `main` now
  without the CI check.
- Created the ruleset "Protect main": PR required, no force push, no deletion, 0 required
  reviews (I can't approve my own PR), no bypass for admin, no "linear history" (it would
  forbid merge commits).
- Added the merge rule to the ticket workflow in `CLAUDE.md`.

**AI failed:** nothing notable.

**I overruled:** AI planned to keep #56 open until #4 and write "Part of #56" in the PR.
I decided to close #56 now and move the two CI items ("CI check required", "failing test
can't be merged") to #4, so that two tickets don't hang in In Progress at the same time.

**Learned:** what a ruleset is, and why bypass is off and 0 reviews are required.

## 2026-10-02 · #59 Sync docs/PLAN.md with board changes

**Task given to AI:** update `docs/PLAN.md` so that it tells the same story as the board after
the planning changes of 2026-10-02 (list of changes in #59).

**AI helped:**
- Built the milestone lists from the real board (`gh issue list`), not from memory, and added
  issue numbers. Issue status is not copied into the plan — it lives on the board, so the plan
  doesn't go stale with every closed ticket.
- Added the new sections: testing approach, translation approach, board and workflow (sprints,
  dependencies, ticket workflow, protected `main`, merge rules).
- Removed the one-time "Execution after approval" steps and the outdated "empty repository"
  paragraph; updated the verification steps (58 issues, Sprint, ruleset).

**AI failed:** nothing notable.

**I overruled:** nothing — I accepted the recommended option for the outdated Context paragraph
(replace it with one sentence about the current state).

**Learned:** tickets change during the project, so the plan and other docs have to be synced
with the board and its settings from time to time.

## 2026-10-03 · Planning: Architecture review

**Task given to AI:** explain how Django works and how BauHelfer is built: how it differs from
a separate backend + frontend, and why there is no classic 3-layer structure. Then: explain the
design of the finished system and its limits, how many users it can handle and how to scale it.

**AI helped:**
- Explained MTV, projects vs. apps, the three settings files and migrations on the example of
  this repo; server-side rendering with HTMX vs. an SPA + API; where Django's layers are
  (views/templates, models/forms, ORM) and when a `services.py` makes sense.
- Drew the final system (Django monolith on Render + PostgreSQL + Claude API, Nominatim, email)
  and listed its technical, product and legal limits.
- Estimated capacity on the smallest Render plan (hundreds of active users, ~50–100 open chats)
  and found the first bottleneck: synchronous Claude API calls block gunicorn workers. Listed
  scaling steps from cheap to expensive (indexes and polling fixes → task queue → bigger
  instance → several instances → Channels).

**AI failed:** nothing notable.

**I overruled:** nothing. Two decisions are still open: whether to show the exact address
before an application is accepted, and whether to add a task queue for translations and email.

**Learned:** the app keeps no state on the server (sessions in the DB, no local files), so it
can run on several servers; the first thing to fix under load is the synchronous AI call, not
the database.

## 2026-10-03 · Planning: Job photos (#64)

**Task given to AI:** I wanted employers to be able to add photos to a job — how much harder
does that make the project? Then: explain each choice in detail (impact on the system,
complexity, time, benefit).

**AI helped:**
- Compared 4 decisions (when, how many, storage, dependencies) by impact on the system,
  complexity, time and benefit. Pointed out that the Render disk is wiped on every deploy,
  that phone photos contain GPS in EXIF (GDPR), and that Django does not delete files with the record.
- Created #64 (labels, M3, Sprint, blocked by #16 and #5, blocks #21), added photo items to #43,
  #44, #45, and synced `docs/PLAN.md`.

**AI failed:** to avoid touching my uncommitted #8 work, it created the PLAN.md branch in a
git worktree in its temporary folder. I couldn't see the branch in VS Code.

**I overruled:** I rejected the hidden worktree because it is not proper git flow. I made
a commit on #8 first, and then the branch was created normally from `main` in the project folder.
For photos I took AI's recommendations, for my own reasons:
- MVP in M3, up to 5 photos — photos make the scope of work easy to understand, so the
  employer doesn't need a long description.
- Cloudflare R2 — easier to set up than AWS, and the free tier has no time limit.
- New dependencies (Pillow, django-storages, boto3) — needed for R2 and for checking and
  resizing images.

**Learned:** why the app must stay stateless to run on several servers, and why uploaded
files can't live on the Render disk.

## 2026-10-03 · #8 Custom User model with role (employer / worker)

**Task given to AI:** implement the custom User model before the first migration: email login,
name, phone, `role`, `preferred_language`, `work_permit_confirmed`, visible in the admin. Tests
first (TDD). I asked it to explain each part, because most of the work is done by Django itself.

**AI helped:**
- Offered four design choices with a recommendation: `AbstractUser` vs `AbstractBaseUser`, one
  `name` field vs first/last name, role required vs empty until onboarding, default language.
- Wrote 15 failing unit tests, then the model, manager, admin and admin forms; then 7
  integration tests for the admin with the Django test client. Checked that the tests really
  catch bugs by breaking the email lowercasing on purpose (4 tests failed).
- Added a case-insensitive email (stored lowercase, login in any case), so one person
  cannot get two accounts as `Anna@` and `anna@`.
- Explained Django on a live demo with a temporary database: migrations and their SQL, the ORM
  generating SQL, the request path (middleware → URL → view → template), CSRF and sessions.
  Then explained the inheritance chain of `AbstractUser`, managers, password hashing, how
  `authenticate()` reaches our code, and the in-memory test database with rollback per test.

**AI failed:**
- The model had a redundant `clean()`: Django's `AbstractUser.clean()` already normalizes the
  email through our manager. Found while AI explained the code against Django's source; removed.
- `ruff format` reformatted files outside the ticket (`config/`); AI noticed it and reverted
  them. `ruff check .` already fails on `main` because the project has no ruff config — left
  for #4 (CI).
- When I asked to update the branch with `main`, AI rebased without checking the current
  branch. Another session had switched to `sync-plan-job-photos`, so the rebase ran there
  first. Nothing was lost; AI found it from the output and rebased the right branch.

**I overruled:**
- Default language `en` instead of AI's `de`: the school course is in English, so first of all
  the project has to fit the learning format, not a real-world app.
- I asked for a 3-layer architecture (views → `services.py` → models). AI showed how to do it
  in Django, then I cancelled it: for learning it is better to keep Django's original structure
  first and understand how it works. I already don't like that the tests live inside
  `accounts/`; I will come back to this when the app grows.

**Learned:**
- How testing works in Django: a temporary database (in memory for SQLite) with every test
  rolled back, and the test client that calls Django directly without a real server.
- How to run the app locally, and how and where the database is created (`migrate` →
  `db.sqlite3`). I want to come back to this later.
- The Django admin is the base for moderation (#45): blocking a user is already the "Active"
  checkbox. I clicked through the admin by hand and looked at the tables in a SQLite viewer.

## 2026-10-03 · #2 PostgreSQL via Docker Compose + env config

**Task given to AI:** take the next ticket after #8 and run PostgreSQL locally with Docker
Compose, so development and tests use the same database as production. Docker was not
installed on my machine, so I installed it myself while AI wrote the tests and config.

**AI helped:**
- Found that the env config was already done in #1 (`django-environ` reads `DATABASE_URL`,
  `psycopg` installed), so no Django code had to change.
- Wrote 2 failing tests first: the database is PostgreSQL, and its major version is 17 (the
  same as on Render). Then `docker-compose.yml` (`postgres:17`, port open to localhost only,
  a volume for the data, a healthcheck), a new `DATABASE_URL` in `.env.example` and the
  `docker compose up -d` command in `CLAUDE.md`. First `migrate` on PostgreSQL ran with the
  custom User model from #8; 24 tests pass.
- Gave install steps for Docker on Ubuntu (Engine and Desktop) and explained Engine vs
  Desktop, and why Docker goes into the system and not into the project's `.venv`.
- Explained the project structure file by file and the path of one request through Django;
  explained that Django apps form a modular monolith, not microservices.
- Explained how tests will run in GitHub Actions (#4): a `postgres:17` service container
  per run instead of `docker-compose.yml`.
- Showed how to check what runs in Docker (`docker ps`, `docker compose ps`, `docker stats`,
  volumes, images, `psql` inside the container).

**AI failed:**
- Put the database test into `config/tests/`. I didn't like test files inside the settings
  folder; moved to a root `tests/` folder before the first commit.
- `ruff check .` still fails on files from #8 and `config/settings/` (no ruff config in the
  project) — left for #4, as before.

**I overruled:**
- AI recommended Docker Engine from Docker's repository; I first chose Docker Desktop, then
  installed Engine after all and use the Docker extension in VS Code instead of the Desktop
  app. Engine runs directly in the system, not in a separate virtual machine, and its
  licence is free.
- AI first suggested moving all tests into one root `tests/` folder. I want tests per app;
  only tests that belong to no single app (database check now, E2E later) go to the root
  `tests/`. This is provisional — I will come back to it before the first E2E ticket (#14).
- AI recommended `restart: unless-stopped` so the database starts after every reboot; I chose
  to start it by hand with `docker compose up -d`: I don't want it running in the background,
  and I want to see explicitly what is running.

**Learned:**
- What a container, an image and a volume are, and why the data survives a restart.
- Why the project is a modular monolith and not microservices.

## 2026-10-03 · #4 GitHub Actions CI: ruff, pytest, coverage

**Task given to AI:** Set up CI that runs ruff and pytest on every PR, measures test and
docstring coverage (fail below 80%), adds pre-commit hooks, a PR template and a CI badge,
makes the check required for merging into `main`, and proves that a failing test blocks
the merge.

**AI helped:**
- Measured the starting point before writing any config: test coverage 99%, docstring
  coverage 35.5% — so the docstring threshold would have failed CI on the first run.
- Wrote `.github/workflows/ci.yml`: a `postgres:17` service container with a healthcheck,
  `uv sync --locked`, `ruff check`, `ruff format --check`, `pytest --cov`, `interrogate`.
- Coverage and interrogate settings in `pyproject.toml`: migrations, tests and server entry
  points not counted; `__init__.py`, `__str__` and nested `Meta`/`TextChoices` skipped by
  interrogate. Thresholds live in `pyproject.toml`, so a local run checks the same as CI.
- Fixed the ruff errors left from #8: migrations excluded from ruff, two unused `# noqa`
  removed, Django-generated files formatted (quotes only). Added docstrings in `accounts/`
  (35.5% → 100%), turning existing comments into docstrings where they already explained
  the method.
- Explained that a `pull_request` workflow runs from the PR itself, so CI works before the
  merge; that pushing workflow files needs the `workflow` token scope (I already had it);
  how `git commit --fixup` + `git rebase --autosquash` fold a fix into an earlier commit.
- Verified the merge block with a throwaway PR #69 (`assert False`): check `test` red,
  merge state `BLOCKED`; closed without merging. Screenshot in my comment on #68:
  https://github.com/AndrewKchn/BauHelfer/pull/68#issuecomment-5973204815

**AI failed:**
- Used `astral-sh/setup-uv@v10` — that tag does not exist (setup-uv only has exact tags
  like `v10.2.0`); CI would have failed with "Unable to resolve action". I expected GitHub
  to reject the YAML file and asked; while checking, AI found the wrong tag. Fixed before
  the first push.
- Wrote a PR template whose "AI usage" headings did not match the `/ai-log` format, and did
  not notice that `gh pr create --body` ignores the template anyway.
- Twice answered me in English although we talk in Russian.

**I overruled:**
- Dropped the PR template from the ticket (struck through in #4): it would only duplicate
  what we already have — PRs are created with `gh pr create --body`, which ignores the
  template, and `/ai-log` already writes the "AI usage" section.
- AI recommended a separate fix commit for the `setup-uv` tag (visible in history); I chose
  to fold the fix into the CI commit: I want a clean history.
- AI recommended a local pre-commit hook (`uv run ruff`, one ruff version from `uv.lock`);
  I kept the standard `ruff-pre-commit` hook with its own pinned version: the local hook is
  not the setup the ruff documentation describes.
- Reviewed every commit separately before it was made, instead of one batch of 4 commits.
- AI was not allowed by its permission settings to change the "Protect main" ruleset; I
  added the required check `test` myself in GitHub settings.

**Learned:**
- Nothing new in the CI idea itself: I set up similar CI on a previous project and was
  already familiar with it. I think checking every change before the merge is the right way.

## 2026-10-04 · #5 First deploy to Render (Frankfurt): gunicorn, WhiteNoise, auto-deploy from main

**Task given to AI:** deploy the app to Render (Frankfurt) with gunicorn and WhiteNoise, with
auto-deploy from `main`. Before starting I asked how to prepare, and to explain again why
Render was chosen and what the alternatives are. I created the Render account (GitHub login)
and the Supabase project myself.

**AI helped:**
- Listed what to prepare: Render account and GitHub app limited to this repo, free-tier
  limits (sleep after 15 min, Render's free database expires after 30 days), the concepts
  gunicorn / WhiteNoise / collectstatic / build vs start.
- Compared Render with Koyeb, Railway, Fly.io, Heroku, PythonAnywhere and a Hetzner VPS
  (EU region, free tier, managed PostgreSQL, effort for a beginner).
- Explained what Supabase changes: Session pooler instead of the IPv6-only direct connection,
  Data API off (Django tables are in `public`), automatic RLS, 7-day pause, 500 MB per project.
  Suggested checking it first with `migrate` from my machine before touching Render.
- Wrote 5 failing tests (`tests/test_deploy.py`), then the settings, `render.yaml` and
  `.python-version`. Checked Render's docs instead of guessing: pre-deploy commands are
  paid-only, uv is supported via `uv.lock`, the default Python would be 3.14.
- Ran the build and start commands locally with production settings: hashed + gzipped static
  files, `http` → `301 https`, wrong `Host` → `400`.
- Explained every line of `render.yaml` and the permissions the Render GitHub app asks for.
- After the deploy, checked the live site and that Render really reaches Supabase (a wrong
  admin login returns the normal error, not a 500).

**AI failed:**
- Promised that `Refs #5` in the first PR would keep the issue open. The PR came from a branch
  linked to the issue (`gh issue develop`), so merging it closed #5 and moved the card to Done.
  I noticed it on the board; the issue was reopened.
- Asked where to run migrations in a quick multiple-choice form with a short explanation.
  I picked the recommended option, and later did not remember making that decision.
- The first implementation produced 7 WhiteNoise warnings in the tests (no `staticfiles/`
  locally); fixed with `WHITENOISE_AUTOREFRESH` in `local.py`.
- Told me to look for the `migrate` output in Render's logs, but it is not there; the cause
  is unknown. Verified via the Start Command in Render settings instead; noted in #5 that the
  final proof comes with the first deploy that adds a migration (#11 / #15).

**I overruled:**
- Database on Supabase instead of Render: it is free without a trial period, and I already
  had a Supabase account. I wanted to set it up first and only rewrite the plan and the
  tickets if it works — the plan, #5 and #46 were updated after the live deploy.
- Free plans only, also for the defense: it is a learning project. The plan said "paid tier
  for the defense"; #46 is now "Demo readiness on free plans".
- Migrations in the start command: I re-decided it after AI explained the options again
  (build / start / pre-deploy). If a migration fails, the site stays on the working version.
- AI called the "no empty host" test weak and offered to delete it; I kept it: it is a
  safety net for future changes to this code.

**Learned:**
- What happens in one deploy: CI → build → start → health check, and why the old version
  stays online if a step fails.
- Why `DEBUG=False` needs WhiteNoise for static files and `ALLOWED_HOSTS` for the host name.

## 2026-10-04 · #6 README: project idea, stack, how to run locally, live link

**Task given to AI:** expand the README (problem and solution, step-by-step local setup, links
to the live app, plan and board), list the new issues #73–#75 in `docs/PLAN.md`, and prove that
each remaining CI gate blocks the merge — #4 only proved it for a failing test (#69).

**AI helped:**
- Calculated how big each deliberate problem must be: coverage was 99 % (127 statements), so
  more than 31 uncovered lines are needed to fall below 80 %; docstrings were 23/23, so more
  than 5 undocumented functions.
- Built the throwaway PR #76: four pushes, one problem each (unused import, `ANSWER=42`, an
  untested function, 8 functions without docstrings plus a test that calls them, so test
  coverage stays green). Ran every check locally first; each CI run failed at exactly the
  expected step and the PR stayed `BLOCKED`. Closed it without merging.
- Wrote the README sections and the PLAN changes (62 issues now).
- Explained why the project uses uv instead of pip (one tool for Python, venv and packages;
  `uv.lock` pins every package on every machine), why login is by email, and that the site and
  the admin use the same account with two login pages.

**AI failed:**
- Did not expect the local pre-commit hook: ruff fixed the unused import itself and stopped
  the commit. The ruff pushes needed `git commit --no-verify`.
- The first README setup was written only from Linux. I ran it on Windows: it did not say
  that Docker Desktop is needed, how to install uv, or what `createsuperuser` asks for.
- Guessed that the slow `manage.py` commands on Windows come from `localhost` resolving to
  IPv6 first. I tested `127.0.0.1` — no change.

**I overruled:**
- Each CI gate in its own push, and a separate "yes" for every push (AI suggested one "yes"
  for all four): I needed a screenshot for every gate.
- Linked PR #76 to #4 as well, with a comment, and added my own terminal screenshots for every
  push as evidence.
- Removed the extended install block (Docker Desktop, uv commands per OS, "tested on Windows")
  from the README and kept only the `createsuperuser` note: I think the teachers know this.
- Stopped investigating the slow Windows commands: the teachers mostly use Macs, and the app
  is already deployed.

**Learned:**
- Why a project has two lines of defence: the pre-commit hook locally and CI on GitHub.
- What `uv.lock` guarantees that `requirements.txt` does not.

## 2026-10-04 · #3 Base layout template with Tailwind + HTMX, mobile-first

**Task given to AI:** create `base.html` (header, navigation, messages, footer) with Tailwind
and HTMX, mobile-first, and lay out the decisions the ticket asks for: component library and
how Tailwind is loaded.

**AI helped:**
- Compared daisyUI / Flowbite / plain Tailwind and CDN / standalone CLI, including the GDPR
  point: a CDN sends every visitor's IP to a third party.
- Checked the latest releases before installing: found that HTMX 4.0 had come out five weeks
  earlier and showed what changed compared to 2.x; verified that pytailwindcss can pin
  Tailwind v4.3.3 and that daisyUI 5 ships one file for the standalone CLI.
- Wrote 7 failing tests first (layout used, viewport, CSS/HTMX linked and served, daisyUI in
  the built CSS, messages, every page template extends `base.html`), then `base.html`,
  `tailwind/input.css`, and the CSS build step in CI and in `render.yaml`.
- Ran production `collectstatic` locally and took a 360px screenshot with headless Firefox.
- Explained template inheritance, why `app.css` is built and not in git, how WhiteNoise
  serves static files, and what HTMX will be used for.

**AI failed:**
- Offered pytailwindcss as a dev dependency, but Render installs with `--no-dev` and must
  build the CSS too. Noticed by AI before installing.
- Wrote a comment at the end of a `.gitignore` line, which git reads as part of the file
  name. Noticed by AI before the commit.
- The first CSS build was 371 KB: Tailwind scanned `daisyui.mjs`, which names every daisyUI
  class. Limited the scan to templates: 30 KB.
- Two static-file tests got 404: pytest always runs with `DEBUG=False`, and WhiteNoise then
  does not look in `static/`. Fixed with `WHITENOISE_USE_FINDERS = True` in `local.py`.
- Said that "allow pasting" in DevTools only applies to one tab; it is remembered for the
  browser profile. And in Brave it did not work for me, so I typed the commands by hand.

**I overruled:**
- Nothing overruled. From the options AI laid out I chose daisyUI (ready classes, works well
  with HTMX), a Tailwind build with pytailwindcss instead of a CDN, and HTMX 2.0.10 instead
  of 4.0 (4.0 is still raw, 2.x has far more material).
- No spec file for this ticket: it is a small task and everything is already in the issue.
- I did the manual checks myself in Brave: 360px, `htmx.version`, a request with
  `HX-Request: true`.

**Learned:**
- How `{% extends %}` and `{% block %}` build one page from `base.html` and a page template.
- Why only the classes used in the templates end up in `app.css`, and why that file is built
  instead of committed.

## 2026-10-04 · Planning: spec files

**Task given to AI:** explain what spec files are, how they differ from what the project
already uses, and add a spec step to the next complex ticket.

**AI helped:**
- Explained spec-driven development: a short file per feature (goal, requirements, out of
  scope, acceptance criteria, open questions) written before tests and code.
- Compared it with `CLAUDE.md`, `docs/PLAN.md`, skills and issues, and with the current way
  of working: decisions made in chat are lost after the session, a spec keeps them in the repo.
- Added a "Spec first (trial)" section and a "Done when…" item to #10.

**AI failed:**
- Called #10 "the next open ticket" without checking blockers; its issue list had cut off at
  50 issues, so #3 and #9 were missing. When I asked what is next, the blockers showed
  #3 → #9 → #10. The spec trial stays on #10.
- Said the memory files contain personal data about me; after checking, it is a short
  profile, the rest is project notes.

**I overruled:**
- Nothing overruled. I decided to try a spec on one complex ticket first and compare it with
  a normal ticket, instead of adding specs everywhere.

**Learned:**
- The difference between a spec, an issue, `CLAUDE.md` and `docs/PLAN.md`, and when a
  separate spec is worth it.

## 2026-10-04 · #79 Mark downloaded daisyUI and HTMX files as vendored

**Task given to AI:** I noticed that GitHub showed the repo as 91 % JavaScript and asked why,
what `tailwind/daisyui.mjs` is and where it came from, how to leave it out of the statistics,
and that the repo docs should say the file is there.

**AI helped:**
- Found the cause with the GitHub languages API: the JavaScript total (350 541 bytes) was
  exactly the size of `daisyui.mjs`; `htmx.min.js` was already skipped because of `.min.js`.
- Explained what the file is: the official daisyUI 5.7.47 plugin from its GitHub releases,
  used only while building `app.css`, never sent to the browser; and why it is kept in the
  repo instead of downloaded on every build.
- Added `.gitattributes` with `linguist-vendored`, and a note in `CLAUDE.md` and `README.md`:
  which files are downloaded, not edited by hand, and how to update them.
- Created #79 with milestone, Sprint and board status, and checked the live site after #78:
  hashed `app.css` (30 KB) and `htmx.min.js` are served, same hash as the local build.

**AI failed:**
- Added a 350 KB third-party file in #3 without thinking about the language statistics;
  I found it on GitHub.
- Copied "(#3)" into the PR #78 title from #77, although most earlier PRs do not have it;
  GitHub adds the PR number itself, so the merge commit on `main` has two numbers
  ("(#3) (#78)"). I asked why it was there.
- Proposed adding the fix as one more commit to PR #78 without checking that it was already
  merged.

**I overruled:**
- AI suggested adding the fix to PR #78. I asked to update `main` first and do it as a new
  ticket with its own branch, following the process.
- I removed "(#3)" from the PR #78 title on GitHub; the merge commit on `main` still has it.

**Learned:**
- How GitHub counts languages (by file size) and what `linguist-vendored` changes.
- Why a downloaded library can live in the repo instead of being fetched on every build.

## 2026-10-04 · #9 Registration, login, logout, password reset

**Task given to AI:** build the account pages with Django's built-in auth views, styled with
daisyUI: register, log in, log out, password reset by email (console backend locally); unit
tests first, then integration tests.

**AI helped:**
- Explained what Django already gives (login, logout, 4-step password reset) and what we write
  ourselves (only registration), and why logout is POST-only and password reset never says
  whether an email is registered.
- Offered choices with a recommendation; I picked: email + password twice only (role in #10,
  work permit in #13), log in right after signup, console email until SMTP in #27, URLs listed
  one by one instead of `include("django.contrib.auth.urls")`.
- Wrote `SignupForm`, `RegisterView`, `accounts/urls.py`, one shared form template
  `_form_fields.html` (field errors under the field, form errors in a red alert) and 6 pages +
  the reset email; tests: 20 unit, 19 integration, 100 % coverage of views and forms.
- After the integration tests passed at once, broke the code twice on purpose (no `login()`,
  email without link) to show that the tests catch it.

**AI failed:**
- Kept Django's default login error "both fields may be case-sensitive". With email login only
  the password is; I found it while testing by hand.
- In #3 it built the CSS with the light theme only and did not ask me, so dark mode works in
  the admin but not on the site; I noticed it.
- Said pushing the branch would run CI; I pointed out that CI runs only on PRs and on `main`.
- Suggested putting the plan lines for #83/#84 into the #9 PR, although they are not about #9.
- A stash conflict when moving the plan change to another branch; fixed.

**I overruled:**
- Asked whether email format is really checked; AI added 6 invalid addresses to the tests
  (no @, no domain, no dot, two @, space).
- After signup I wanted email verification, so that nobody creates fake accounts, and Google
  login, because it is faster and easier: created #81 (email verification, M4, after SMTP in
  #27) and #82 (Google sign-in, Stretch, only if time is left).
- Dark mode and colours: split into #83 (colours + dark mode, M2) and #84 (logo, icons,
  images, Stretch — after the main features).
- The plan lines for #83/#84 do not belong to this ticket: instead of AI's separate branch
  from `main`, I chose a branch on top of #9, rebased after the merge.
- The email is hidden in the header on phones: I decided to leave it until the menu in #10.
- Shortened AI's new login error to "Wrong email or password." — that the password is
  case-sensitive is obvious.
- Commit order: integration tests first, then the fix with its tests as a separate commit,
  because it is a bug fix (AI suggested the other way round).

**Learned:**
- Which auth views Django gives and why logout must be POST.
- Why password reset gives the same answer for unknown emails.

## 2026-10-05 · #89 Allure test report: tests grouped by story

**Task given to AI:** after #9 I asked whether the project needs test documentation: at work
we had Jira, where every test case was easy to read. I wanted a document that explains in
plain language what each test does, grouped by story. This became #89: an Allure report built
in CI and published on GitHub Pages.

**AI helped:**
- Explained why test cases written by hand go stale and the tests themselves do not; built a
  quick prototype catalog from the 80 existing tests to show what is possible.
- Checked allure-pytest's source (2.16.2) in a throwaway environment instead of guessing: labels
  can be added as pytest marks at collection time, the title comes from
  `__allure_display_name__`, the docstring is the default description.
- Wrote `tests/story_labels.py`, a pytest plugin: story = "#N" + issue title, epic =
  milestone, a link to the issue, the first docstring line as the title, the steps as the
  description, Suites = level → story; a test without story, docstring or file level stops the
  run. Tests first: 16 unit + 8 integration (pytester runs a real pytest with Allure).
- Added docstrings (short line + steps) and `story(N)` to all 80 existing tests, and checked in
  git history that no test file mixes tests from different stories.
- CI: `stories.json` from `gh issue list` with the built-in token, the report built also when
  tests fail, kept as an artifact, published from `main` to Pages without blocking the Render
  deploy; a result line on the run's Summary page. Verified the action versions from their
  releases before using them.

**AI failed:**
- Its first idea, steps generated from the code, gave lines like "Check 5 results" — useless
  for a reader. AI showed it honestly and proposed docstrings instead.
- The report showed 103 tests instead of 95; I noticed it. The pytester runs inside the same
  process wrote their sample tests into our report. Fixed by running them in a separate process.
- The first in-process pytester run also set up Django twice; found by the test run.
- The script that added the docstrings put them under existing comments, with an extra blank
  line; AI saw it in the diff, reverted and redid it.
- Said four test files needed a level in their docstring; the strict check found five.
- Allure 3 groups the tree by files by default; AI found it while checking the report and set
  the grouping explicitly.
- The issue link was drawn as a bug icon (Allure's "issue" type); I noticed it.

**I overruled:**
- The Jira-like catalog was my idea; I chose Allure instead of AI's self-written catalog
  script, because I know it from work and it also shows the result of every run.
- AI proposed a `Story: #N` line in every docstring; I said that is too much for every test and
  suggested tags: one `story(N)` per file, a test from another ticket gets its own.
- I asked to take the story title from GitHub by its number, and to use the docstring as the
  test name in the report. I wrote "#9" only as a link idea; since the link is there anyway, the
  marker takes just the number.
- After looking at the report: removed the features (issue labels) I had chosen first, grouped
  Suites and the tree by level (Unit / Integration) instead of milestone, hid the technical
  labels, kept only the new Allure 3 view instead of the classic one: it has fewer tabs, so
  there is less noise, and everything is visible on the first page.
- I installed Node.js myself to build the report locally; I chose the strict check.
- I wanted to see that everything works on GitHub before writing this log: AI opened the PR as a
  draft first. I added screenshots of the report, the artifact upload log and the Summary page as
  evidence: https://github.com/AndrewKchn/BauHelfer/pull/90#issuecomment-5994763477
- Kept the plugin in `tests/`, although that folder is not counted for coverage.

**Learned:**
- How a pytest hook adds labels to the tests at collection time.
- Why tests must not call the network.

## 2026-10-05 · #88 Security notes: docs/SECURITY.md

**Task given to AI:** write `docs/SECURITY.md` for reviewers: what BauHelfer protects, how,
where in the code, which tests check it, known limitations, and how to report a vulnerability.
Before deciding anything I asked AI to explain each attack (user enumeration, open redirect,
session fixation, CSRF, HTTPS settings) and why production settings differ from local ones.

**AI helped:**
- Checked every protection against the code and tests and found five with no test:
  same login error for an unknown email, `?next=` to another site, new session id on login,
  CSRF, HTTPS-only production settings.
- Wrote 6 tests for them. For each one it broke the protection on purpose (mutation check)
  to show that the test turns red.
- Ran `manage.py check --deploy` (I ran it myself first) and explained the three warnings:
  W020 only appears locally, W005 and W021 are accepted because we have no own domain.
- Pointed out that a CSRF test on the login page proves nothing, because `LoginView` is
  protected by its own decorator. The test uses the signup form instead.
- Wrote `docs/SECURITY.md` and checked by script that every link and test name in it exists.
  Also created #91 (login rate limiting).

**AI failed:**
- Pushed the branch to GitHub although I had only said yes to the commit. Our rule is no push
  without an explicit yes. No harm was done (it was the ticket branch, and CI did not run), but
  AI reported it itself.
- The deploy-check test passed locally but failed in CI (`security.W009`, weak secret
  key): it set `SECRET_KEY` in the environment, but `base.py` had already read the short
  CI key. My `.env` has a long key, so only CI found it. Fixed by setting the key directly.

**I overruled:**
- AI offered three options: tests for all five gaps, document only, or tests for some. I chose
  tests for all five.
- For production settings AI asked me to choose between `check --deploy` and plain asserts.
  I asked "why not both?", because two ways cover more cases. It turned out the deploy check
  does not look at `SECURE_PROXY_SSL_HEADER` at all, so now there are 6 tests instead of 5.
- I asked for a link to `SECURITY.md` from the README; AI also added it to `CLAUDE.md` and the
  plan.
- I removed the "AI usage" section from PR descriptions: it made the PR too long, and this log
  already has everything. Changed in `/ai-log`, `CLAUDE.md` and the plan.

**Learned:**
- Which security problems a web app can have and how each one is solved.
- How much of this a framework like Django gives out of the box: my part was to switch it on
  and prove it with tests.

## 2026-10-05 · #93 Docs sync at the end of each sprint + /sprint-docs skill

**Task given to AI:** new questions and ideas keep coming up during tickets, and I was updating
the docs a little in every ticket. I asked for ideas on doing this once, at the end of each
sprint.

**AI helped:** suggested three parts that work together: a "Docs sync — Mx" issue per sprint
that collects ideas as comments (not a file in the repo, which would cause merge conflicts
between branches); a Docs sync ticket as the last ticket of each milestone; and a `/sprint-docs`
skill that drafts the doc changes from the comments, the sprint's issues, commits and AI_LOG
entries. It created the eight issues (#93–#100) with "blocked by" links to the E2E tickets,
updated `CLAUDE.md` and `docs/PLAN.md`, and applied the new rule to this ticket: the missing
`PLAN.md` entries for #93–#100 became a comment in #94 instead of an edit here.

**AI failed:** its script for setting the Sprint field on the board had two bugs (an empty item
id, then an iteration set by name, which `gh` does not support); the third try was blocked by
Claude Code's permission check, so I set the Sprints by hand on the board.

**I overruled:**
- `docs/SECURITY.md` updates move to the end of the sprint, although the rule "update it in the
  same branch" had only just been added in #88 (AI presented this as a trade-off). I want a
  ticket's branch to contain only what belongs to its story's functionality, without small doc
  edits; at the end of the sprint the whole security picture is seen at once.
- AI recommended one exception and I agreed: `CLAUDE.md` is still fixed in the ticket that makes
  it wrong, because Claude must be up to date — it works from that file.

**Learned:** a per-sprint issue collects ideas without merge conflicts that a shared file would
cause; updating docs once a week means they can be behind for a few days, and the comments make
sure nothing is forgotten in the meantime.

## 2026-10-06 · #10 Role selection and onboarding flow

**Task given to AI:** after signup a new user must choose "I need workers" or "I am looking
for work" and must not be able to skip it; then go to the profile form of that role, with a
menu that differs by role. This ticket was a trial of spec-driven development: a spec with the
decisions first, then failing tests, then code. Before the spec I asked AI to answer the
likely defense questions and to explain middleware, the `auth` context processor and how the
role form is sent, so I could decide with understanding.

**AI helped:** drafted `docs/specs/onboarding.md` with requirements, acceptance criteria
AC1–AC10 and five open questions, each with options and a recommendation. Wrote 18 unit tests
(form, middleware with `RequestFactory`, `get_profile_url`) and 22 integration tests,
including a CSRF test and "a worker cannot become an employer by posting the form again".
Implemented `OnboardingMiddleware`, `RoleForm`, `RoleSelectView`, placeholder profile pages
and the role menu. It checked that the tests really guard the code: with the middleware
turned off, or the "role already chosen" check removed, 3 tests failed each time. It
predicted that 5 tests from #9 would break (their user had no role) and fixed them with a
minimal change. It also created three local test users (worker, employer, no role) so I
could click through the flow myself.

**AI failed:**
- The header overflowed on phones: at 360px the logo, role link, email and "Log out" did not
  fit (about 460px). AI had not counted the width, and the test client cannot see layout.
  I found it in the browser.
- AI pushed the branch expecting CI to run, but CI runs only on pull requests and on `main`.

**I overruled:**
- For the phone header AI offered a ☰ menu button, hiding the email again, or a two-line
  header. I chose the menu button but asked to keep the user's email next to it, so it is
  always visible who is logged in.
- I asked to open the PR before the AI_LOG entry (CLAUDE.md says the other way round) so CI
  would run earlier and serve as evidence for "Done when…".

**Learned:**
- How a request passes through middleware, and why deny-by-default is safer than a check in
  each view.
- Hiding a button is not security: the server must check, and tests prove it.
- When a page looks wrong after a CSS change, reload without the cache first: the menu seemed
  to stretch the header, but it was my browser's cached old CSS, not the code.
- Spec trial: writing the spec first was worth it — the decisions were mine and written down
  before any code, and the tests came straight from the acceptance criteria. We keep specs for
  complex tickets.

## 2026-10-06 · #83 Brand colors and dark mode

**Task given to AI:** replace daisyUI's default black-and-white light theme with our own
construction-coloured theme, in a light and a dark variant; dark must follow the phone's
setting, text and buttons must pass WCAG AA contrast. I asked to see the colour proposals
running, not only as hex codes.

**AI helped:** proposed three palettes with computed WCAG contrast for every pair, then ran
three dev servers side by side (ports 8001–8003, one CSS build each, nothing changed in the
repo) so I could compare them in both themes. Explained the difference between hand-written
CSS variables and daisyUI's theme plugin when I could not choose. Before writing tests it
built a probe theme to see the real CSS daisyUI generates, and found that the plugin does not
fill in missing variables (no `--radius-box` at all), so every theme sets all 28. Wrote 30
tests: unit tests that compute the WCAG formula from `input.css` (after checking the formula
itself against known values) and integration tests on the built `app.css`.

**AI failed:**
- It first recommended hand-written CSS variables because they matched the ticket's wording
  ("no new dependency"). When I asked what is better for the whole app, it changed its
  recommendation to the theme plugin.
- The desktop header from #10 (plain-text menu row when logged in, real buttons when logged
  out) looked inconsistent; AI had not noticed it. I found it while checking the pages.

**I overruled:**
- AI recommended palette B (yellow + charcoal, highest contrast). I chose C (navy + safety
  orange): I liked it more and it looks more solid.
- For the header AI suggested turning the desktop links into buttons. I decided to use the
  phone's dropdown menu on every screen width instead, so it is the same everywhere. It is a
  separate ticket (#103), not part of #83.

**Learned:**
- How `prefers-color-scheme` switches the theme in the browser, without JavaScript or server
  code.
- What WCAG contrast 4.5:1 means and how it is computed.

## 2026-10-07 · #11 Worker profile: team size, skills, languages, legal status

**Task given to AI:** build the worker profile from the plan (team size, skills, languages,
legal status, district) with a spec first, like #10. I asked to discuss the skill storage and
the district in more detail before deciding.

**AI helped:** offered every open question with options and a recommendation, and explained the
trade-offs: skills in code (`TextChoices` + PostgreSQL `ArrayField`, translated by `.po` files)
vs. a database table; how a district list would work with the future map (#41, #42). Wrote the
spec `docs/specs/worker-profile.md` (R1–R9, AC1–AC13, my decisions D1–D8), 29 failing unit
tests, the model with a database `CheckConstraint` for team size 1–10, two forms on one page
saved in one transaction, a read-only profile card without contact details (for employers in
#23), 403 for other roles, the admin inline and 25 integration tests. It checked one of its own
tests by breaking the code on purpose.

**AI failed:**
- A comment in the edit view said `all([...])` was needed so both forms show their errors. The
  mutation check (replacing it with `and`) showed the test still passed: `form.errors`
  validates by itself on first use. The comment was corrected.
- Its skill name "Drywall / plastering helper" did not fit one line on a phone, and the profile
  page did not handle a long name without spaces (the page scrolled sideways). I found both
  while trying the form in the browser.
- It rebuilt the CSS without `--minify`, and two theme tests from #83 failed. It found the
  cause: those tests only match minified CSS, while the dev command (`--watch`) is not
  minified. Posted as an open question in #94.

**I overruled:**
- AI planned a district for workers (from the plan) and recommended "one home district". I
  asked what it is for: "if a person applied for a job, they already know how far it is and
  they agree". No feature needed it, so we dropped it (GDPR data minimisation). The district
  list moves to the job (#15).
- I split "drywall / plastering helper" into two skills and added "bricklayer's helper": "if
  someone lays bricks, I think they may need a helper".
- On a phone the profile showed each label above its value; I asked for one line, label and
  value side by side.
- I changed the ticket workflow: draft PR and CI first, then the "Done when…" items are ticked
  without asking again, then `/ai-log`. I want to see CI first: if it fails on GitHub for some
  reason, I can still fix it, and the AI_LOG commit stays the last one.

**Learned:**
- Why team size is checked in the form *and* in the database.
- Why the card employers will see has no phone or email.

## 2026-10-07 · #12 Employer profile

**Task given to AI:** build the employer profile (company or personal name, trade) with a short
spec first, in the same pattern as the worker profile (#11). I asked to discuss how to store
the trade before deciding.

**AI helped:** compared a fixed trade list with free text (translation by `.po` files, typos,
where the trade is used) and proposed 15 trades, including "private person" and "other". Wrote
the spec `docs/specs/employer-profile.md` (R1–R11, AC1–AC11, my decisions D1–D3), 16 failing
unit tests, the `EmployerProfile` model and form, the two pages, the admin inline and 23
integration tests. Instead of copying the worker views it moved the shared parts into
`RoleRequiredMixin`, `ProfileView` and `ProfileEditView`; the #11 tests passed unchanged.
Drafted six comments for the M2 docs sync (#94) and the PR.

**AI failed:**
- The employer page used the company name as its title. daisyUI's `card-title` is a flex box,
  so a long name without spaces ran out of the page on a phone. I found it in the browser; the
  first fix (`wrap-anywhere`) was replaced when I compared the two profile pages (see below).
- "Private person / own renovation" did not fit its badge on a phone. I found it in the browser.
- It rebuilt the CSS without `--minify` again, and the two theme tests failed again — the same
  open question as in #11 (already in #94).

**I overruled:**
- AI recommended one trade per employer; I chose several: one firm can work in related trades.
- I added an idea: users should be able to get missing trades added (through support or
  another way). Recorded in #94, not built.
- I found that `/accounts/` and `/accounts/profile/` give 404. AI recommended fixing it in this
  branch and started; I rolled it back and moved it to #94: it is not part of this ticket.
- I asked AI to compare the worker and employer models and forms. They matched, but the pages
  did not: the employer title showed the company name (twice on the page). I made the title
  "My company", like "My profile" for workers, and dropped the `wrap-anywhere` fix.
- I shortened "private person / own renovation" to "private person"; long names in other
  languages are revisited in M5.
- AI wrote "the student" in the #94 comments and the PR. I asked for the first person instead
  ("I chose…"): they are posted from my account.

**Learned:**
- Why a flex title does not wrap a long word, while a grid cell with `min-w-0` does.
- Why changing a choice label needs no new migration when the migration is not shared yet.

## 2026-10-07 · #103 Header: same dropdown menu on desktop as on phone

**Task given to AI:** pick a small next ticket after #12, then build #103: show the logged-in
links in the phone's dropdown menu on every screen width (my decision from #83).

**AI helped:** compared three small M2 tickets (#85, #103, #13) and recommended #103. Showed
how the header worked (two copies of the links through `_nav_links.html`, a hidden logout form
submitted by two buttons) and offered three options for the partial and the form. When I asked,
explained in detail why the partial and the hidden form existed and why both stop being needed
with one menu. Wrote two failing tests (each link appears once, the dropdown has no `*hidden`
class, the "Log out" button sits inside the POST form), the new header, and three comments
for #94.

**AI failed:** after moving "Log out" into a form, daisyUI styled the form as the menu item:
the whole row lit up on hover, but only the text was clickable. AI found it by reading
daisyUI's CSS rule before I tried it, and fixed it with `block p-0` on the form and padding on
the button.

**I overruled:** nothing this time — I asked for a fuller explanation of the options, then
chose the recommended one (no partial, logout form inside the menu item).

**Learned:**
- Why logout must be a POST form with a CSRF token, not a link.
- Why a daisyUI rule inside `:where()` loses to a Tailwind utility class.

## 2026-10-08 · #13 Work-permit confirmation checkbox at signup

**Task given to AI:** update `main` and explain the catch in #13, then build it with a spec
first.

**AI helped:** found three catches before any code. (1) At signup there is no role yet (#10),
so a checkbox "for workers" cannot be there. (2) The model had only a boolean, no date.
(3) There is no apply view until #22. For each it offered options with a recommendation.
Wrote the spec `docs/specs/work-permit.md` (decisions D1–D7) and failing tests, including the
first migration test in the project: Django's `MigrationExecutor` moves the database back,
creates old data, migrates forward and checks it. Then wrote the code: one date field instead
of the boolean, a hand-written migration (add the field → copy the data with `RunPython`
→ remove the old field, reversible), `WorkerUserForm`, `User.can_apply()` for #22, the
display on the profile page and card, and the admin field. Also drafted Docs sync comments
and suggested moving the "cannot apply" check into #22's "Done when…".

**AI failed:** one failing test passed by mistake (`test_saving_again_keeps_the_first_date`):
`refresh_from_db()` does not reset an attribute that is not a model field yet. AI noticed it
in the failing-tests run and changed the test to read the user from the database again.

**I overruled:** nothing this time. I chose the recommended option for every question:
checkbox in the worker profile, not at signup; one date field; `can_apply()` now and the view
check in #22; the checkbox in a `WorkerUserForm`; keep the first date; employers see only
"confirmed"; a data migration that keeps existing confirmations. Why not at signup: I wrote
the issue early, when it was not clear yet where the checkbox belongs. While building it, it
became clear that it concerns only workers, so it belongs in the worker profile form.

**Learned:**
- Why one date field is better than a boolean + a date.
- What a data migration with `RunPython` and the historical model `apps.get_model` does.

## 2026-10-08 · #85 CI and deploy triggers: fix comment, skip Render deploys for docs-only changes

**Task given to AI:** update `main`, delete the old local branch, then do #85.

**AI helped:** deleted the merged branch of #103 (PR #107). Rewrote the first comment in
`ci.yml`: CI runs on pull requests and on pushes to `main`, not on every push, and the
`push: main` run stays because it checks the merged result and Render deploys only after the
checks on that `main` commit pass (`autoDeployTrigger: checksPass`). Added a `buildFilter`
with `ignoredPaths` to `render.yaml`. Before I chose, it listed the extra files that do not
change the site and explained the one risk of the filter: a wrongly ignored file means the
site does not update. It checked that no site code imports from `tests/`.

**AI failed:** nothing notable.

**I overruled:** nothing this time. I chose the recommended option for every question:
seven extra dev-only files in the filter (`conftest.py`, `allurerc.json`,
`docker-compose.yml`, `.pre-commit-config.yaml`, `.env.example`, `.gitignore`,
`.gitattributes`); no unit test for `render.yaml`; the `docs/PLAN.md` title change goes to
Docs sync M2 (#94), not this ticket. No test because I did not want to add a dependency
(`pyyaml`) for one check; I will check it by hand: Render should show "skipped" on the next
docs-only merge.

**Learned:**
- Why CI runs again on `main` after the PR was green.
- How `ignoredPaths` decides: a deploy is skipped only if every changed file matches.

## 2026-10-08 · #109 Phone number accepts any text

**Task given to AI:** do #109, which I opened while testing #13: the phone field accepted any
text, but employers will call this number after accepting an application (#25). The rule
was already in the issue: a number callable from a mobile phone, `+` and a country code or
`0` and a German area code, 10–15 digits, no new dependency.

**AI helped:** wrote `validate_phone` (a short regex for the start and the allowed characters,
plus a separate digit count) and put it on the `User.phone` model field, so both profile forms
and the admin use it; the migration only changes the field description, no SQL. Explained why
`[0-9]` and not `\d` (Python's `\d` also matches Arabic digits) and why `type="tel"` is only
convenience, not validation. Wrote 27 unit tests first, then 7 integration tests that run for
both roles and check the admin. Found two old tests from #13 that saved "+49 170 1" (5 digits)
and fixed them. When I asked what happens to wrong numbers already in the database, it
explained that a validator only runs when a form is saved, so old rows stay, and how to handle
this with real users: count first, fix only unambiguous numbers in a data migration, ask users
to correct the rest, never delete silently, add a database constraint last.

**AI failed:** it first put the `type="tel"` widget in `Meta.widgets`; ruff rejected it (RUF012,
a mutable dict on the class), so it moved it to `__init__`, like `team_size`.

**My part:**
- AI recommended rejecting "+49 (0) 151 …". I did not add a rule for it: I have not seen
  numbers written like that in Germany, people write either +49… or 0…. Such a number
  passes; it is noted as a known limitation in #94.
- I first agreed to a placeholder "+49 151 12345678", then changed it to a hint under the field
  ("For example +49 151 12345678 or 0151 12345678."): a bare number in the field does not
  say that it is an example.
- I checked the result by hand locally, on a laptop and on a phone, as a worker and as an
  employer: a wrong number shows the error, a valid one is saved as typed, the phone opens
  the number keyboard.

**Learned:**
- Why a validator on the model also protects the admin, but not the rows already in the
  database.
- Why a migration appears even though the database does not change.
- How I would clean up wrong numbers if real users already had them.

## 2026-10-09 · #14 E2E tests (Playwright) and coverage review for M2

**Task given to AI:** do #14, the first E2E ticket: set up Playwright with Django's
`live_server`, add a CI step for the browser, cover the M2 flows (register → role → profile,
login / logout, password reset), review coverage, decide the test folder layout and write
`docs/TESTING.md`.

**AI helped:** set up `pytest-playwright` and found that Django refuses database calls next
to Playwright's event loop (`SynchronousOnlyOperation`); the fix, `DJANGO_ALLOW_ASYNC_UNSAFE`,
is set only in `tests/e2e/conftest.py`. Wrote 4 E2E tests and checked them by breaking the code
on purpose: without `{% csrf_token %}` in the logout form the test fails with "CSRF verification
failed", a 500 px block makes the phone test fail with "180px wider than the screen". Turned
on branch coverage; it found two untested branches, now tested (100 % lines and branches).
When I said the tests got too slow, it measured and found the cause: PBKDF2 takes 0.7 s per
password, so it switched tests to an MD5 hasher (full run ~2 min → ~30 s). Compared CI logs
before and after `--only-shell`.

**AI failed:**
- An E2E test matched "Name" and "Company name" at once (`exact=True` was missing).
- It first credited `--only-shell` for the faster CI; the logs showed most of the 3.5 minutes
  was a slow Ubuntu mirror (`apt`), which the flag does not fix.

**My part:**
- AI suggested a phone-width test for the worker only. I asked why only the worker, then
  chose one signup flow per device: the worker on a 360 px phone, the employer on a laptop,
  instead of a separate phone test for both roles. This way similar flows cover both the
  laptop and the phone view, and a worker is more likely to use a phone. Employers will use
  phones too; that case will be checked in the ticket where they create jobs.
- I did not accept the slower tests (E2E 11 s → 27 s) and asked to re-check; that is how the
  slow password hasher was found. I asked for a unit test that production still uses PBKDF2.
- I asked to add `test-results/` to `.gitignore` (Playwright traces hold the typed passwords).
- I watched every E2E flow in the browser with `--slowmo 500`, replayed them in the Trace
  Viewer and read the CI logs on GitHub.

**Learned:**
- Nothing new about Playwright itself: I had used it before.

## 2026-10-10 · #94 Docs sync — M2

**Task given to AI:** do the first "Docs sync" ticket with `/sprint-docs`: handle the 38
comments collected in #94 during M2, check `docs/PLAN.md`, `CLAUDE.md`, `docs/SECURITY.md` and
`README.md` against the board and the code, and propose for each comment: into a doc, a new
issue, or rejected.

**AI helped:** checked every test, class and file named in the comments with grep before
proposing them for `SECURITY.md` (all exist). Counted the issues: the board had 81, PLAN.md
listed 71. Found what #14 had already done (the 360 px check) and which comments the later
ones had made out of date (`_nav_links.html`, removed in #103). Drafted the changes as a table
plus before → after per doc. When I asked about the theme tests, it built `app.css` with and
without `--minify` and showed the difference. That is how it found that
`test_built_css_has_no_builtin_daisyui_themes` always passes on unminified CSS: the test could
not fail. After my "yes" it edited 5 docs, created #113–#115, added notes and "Done when…"
lines to 11 future issues and answered all 38 comments with the commit or issue.

**AI failed:** nothing notable. It checked the `CLAUDE.md` commands by reading them and by the
green CI run, not by running each one.

**My part:**
- I accepted the recommendations for renaming #13 (the checkbox is in the worker profile, not
  at signup), for turning two ideas into Stretch issues (#114, #115) and for putting notes for
  later tickets into those issues instead of PLAN.md: whoever starts #22 opens #22 and sees
  the note there; in PLAN.md it would have to be looked for.
- On the theme tests I asked for a fuller explanation before deciding. I chose to fix the test
  (#113, M3), not to add `--minify` to the watch command: the cause of the bug is in the
  test, so it has to be fixed, not hidden.
- "My part" instead of "I overruled" was my idea from #109; now it is the entry format and
  the `/ai-log` skill uses it.

**Learned:**
- Why a test that cannot fail is worse than a red one: it looks like protection but checks
  nothing.
- Why sprint notes go into the issue that needs them.

## 2026-10-10 · Planning: AI_LOG review

**Task given to AI:** after merging #94 I asked AI to go through the closed issues for
unticked "Done when…" items, then to review the whole AI_LOG: are the steps of the process
logical, and does it look as if AI did everything and I did not take part? I have not written
a line of code myself.

**AI helped:** confirmed with the CI and deploy history that the docs-only merge of #94 did
not deploy (CI green on `main`, no new Render deploy; #14 had deployed 2 minutes after its
CI). Found unticked items in six closed issues, ticked those with evidence (#7, #58, #59, #88)
and raised two without it (#13, #58). The review listed what is clearly mine in the log
(product decisions, overruled recommendations, bugs I found by hand) and its weak spots:
repeated AI mistakes that were only logged, not fixed (the theme tests and `--minify` came up
three times before #113); a lot of process work compared to features; sprint dates on the
board that do not match the real pace; and entries where I accepted every recommendation
without saying why.

**AI failed:**
- In #85 it promised that Render would show "skipped" for a docs-only merge. Render shows
  nothing; the only evidence is that no deploy appeared. I found it on Render after the merge.
- It added a "Done when…" line to #22 without reading the list first. The same item was
  already there, so I had to remove the duplicate.

**My part:**
- I asked for the review and the question "does it look like I did nothing?" myself.
- Instead of waiting for an AI_LOG entry as proof for #85, I posted a comment with a
  screenshot of the GitHub deployments.
- For #58 (strike through the dropped "AI usage" part) and #13 (leave "cannot apply"
  unticked, the check moves to #22) I accepted the recommendations: the options were small
  and the recommendation matched what I wanted.
- AI suggested that I write #113 myself. I postponed it to the end of the sprint: the review
  showed that the process now outweighs development, so I need to work on features.

**Learned:**
- The process now takes more time than the product; M3 should focus on features.

## 2026-10-10 · #117 /ai-log: ask why when every recommendation was accepted

**Task given to AI:** make `/ai-log` ask for the reason when I accepted every recommendation.
This came out of the AI_LOG review (see the previous entry).

**AI helped:** created #117 and wrote one rule in `.claude/skills/ai-log/SKILL.md`: if I
accepted every recommendation, the draft does not say only "I chose the recommended option"
but leaves `TODO: why you accepted them` and asks me. The first run was this entry's draft.

**AI failed:** in the review it first counted #13 among the "small" tickets. In fact #13 had a
spec, seven decisions and a data migration.

**My part:**
- I pointed out that the tickets where I accepted everything were small, but that this is
  not obvious from the log. This ticket came out of it.
- I accepted the wording of the rule: the options were small and the recommendation matched
  what I wanted.

**Learned:**
- Why accepting every recommendation needs a reason in the log, too.

## 2026-10-10 · #15 Job model and migrations

**Task given to AI:** start #15 (after updating `main` and deleting merged local branches):
the `Job` model, its migration and the admin, following the ticket workflow — spec, failing
tests, implementation.

**AI helped:**
- Proposed the field design and wrote a short spec, `docs/specs/job.md` (D1–D8), with the
  open questions for me before any tests.
- Wrote the failing unit tests (model, admin, and a new root test `tests/test_migrations.py`
  that fails when a model changes without a migration), then the `jobs` app: `Job` with
  validators and two database constraints, the `District` list (25 Stadtbezirke + "outside
  the city"), `MINIMUM_WAGE`, the admin. 373 tests green, CI green.
- Explained on request: how the Django admin relates to jobs and where its pages come from
  without our own views; which "framework steps" we fill in this ticket (mostly declarations,
  the only hook is `__str__`); and how browser validation relates to the model — checked on
  the real admin form: the browser gets `min="0"` for hours and workers, not 1–10.

**AI failed:**
- It ran `migrate jobs` only, so the migration `accounts 0005_phone_validator` from #109 was
  still unapplied and `runserver` did not start for me. Fixed with a plain `migrate`; this
  also showed that `CLAUDE.md` did not list `migrate`.
- It did not raise that one `MINIMUM_WAGE` without a date lets a job posted in 2026 for 2027
  pass at 13.90 € (14.60 € from 2027). It came out only when I asked why the rate is in code.

**My part:**
- AI recommended an integration test through the admin "add job" page; I moved integration
  tests to #16, where the job pages and forms are: I think they do not belong to this ticket.
  The "Integration tests" item in #15 stays unticked.
- AI recommended 1–20 workers per job; I chose 1–10, the same as `team_size`. Jobs here are
  small, short-term side jobs, and a crew of 10 already has a big margin.
- I asked why the minimum wage is a constant in code; this found the 2027 problem. I decided
  to check the rate against the job's date in the #16 form and added that item to #16.
- I asked whether browser validation matches the model; this found the `min="0"` gap. The idea
  to mirror the limits as HTML attributes is in #16.
- I asked to add `migrate` to the commands in `CLAUDE.md`.
- I checked the admin by hand (employer list, rate 13.89, 0 / 11 workers, 11 hours) and posted
  a screenshot in the PR.
- I accepted the other recommendations (spec first, job type = `Skill`, date + start time +
  hours, 1–10 hours by § 3 ArbZG): they matched what I wanted.

**Learned:**
- Why model validators run in `full_clean()` (forms, the admin) but not in `save()`, and why
  the browser does not get them — only what Django knows from the field type.
- How the admin builds its pages from a model without our own views: Django's `ModelAdmin`
  views, our class only configures them.

## 2026-10-11 · #16 Create / edit / cancel job (employer)

**Task given to AI:** start #16 following the ticket workflow — the first ticket through the
whole Django pipeline (URL → view → form → model → template). The plan from #15 was that AI
draws the request path and writes the spec and failing tests, and I write the implementation
step by step under its guidance.

**AI helped:**
- Drew the request path (Mermaid) marking what Django gives and what we write, gave 4 defense
  questions, and asked 8 open questions with recommendations; wrote the spec
  `docs/specs/job-form.md` (R1–R16, AC1–AC18, D1–D8).
- Wrote the failing unit tests (minimum wage by date, form, `Job.objects.open()`), dates
  counted from today so they don't expire in 2027.
- Wrote the implementation: `MINIMUM_WAGES` in settings with `minimum_wage_on()`,
  `JobForm` (date not in the past, rate ≥ minimum wage of the job's date, date/time pickers
  and 1–10 limits as HTML attributes), four views with shared mixins (employers only, profile
  required, own open jobs only → 404), templates, menu links.
- Explained on request how the files fill Django's gaps (startup vs one request, hooks,
  class diagram), and how `request.user.jobs.open()` turns into one SQL query and a 404 —
  checked against Django's `get_object()` source and the real SQL. Both went into my defense
  notes.
- While drafting the security comment, found that the job forms had no CSRF test; added two
  (POST without token → 403, token on every form page) and mutation-checked them.
- Compared the pages with the UI mockup and changed them to match: the form without a card,
  short fields side by side, the mockup's labels and error text; "My jobs" cards with
  "Type · day" and a status badge. 423 tests + 4 E2E green.

**AI failed:**
- In #15 it put `MINIMUM_WAGE` in `jobs/models.py` without checking #17, which asked for
  settings. Found when I asked why the rate is in the model.
- It called the rates dict a "table", which made me think of a database table.
- It wrote the integration tests together with the failing unit tests, against the order in
  `CLAUDE.md`. Found when I asked why.
- Its first CSRF test expected one token per page and failed: the logout form in the header
  has one too.
- In the spec it named the wrong ticket for translation (#38 is reviews, translation is #32),
  and its D8 advice (a visible language drop-down) missed that the translator itself can
  detect the language.
- Its first draft of this entry left out my mockup idea, although it had a note to add it.
- The mockup layout broke at phone width, found by me in the browser: a detail line wrapped
  inside "1 worker", the status badge width changed the wrapping, the longest district
  (52 characters) could not wrap at all, and the browser's calendar icon covered the date.

**My part:**
- My idea (during #15, logged here because #119 was already merged): UI mockups of the
  finished app right after the plan. AI drew 8 phone screens as a Design canvas. Seeing the
  UI shows missing or unwanted features much earlier than a text plan — this should have been
  done at the start. The canvas stays frozen as "UI as planned in M3"; in M8 I put
  screenshots of the real app next to it for the defense.
- I asked to make the #16 pages look like the mockup before merging. Two conflicts I decided:
  date · start · hours instead of the mockup's "From · To" (the model keeps start + hours,
  #15 D2); and no language drop-down. My reason: the language was chosen only for the
  description — if there is a choice, the whole job should be in that language. It turned
  out the description is the only free text, so the drop-down went, and #32 will detect the
  language (D8 revised).
- I moved the minimum wages to `config/settings/base.py` and checked that the #15 decision
  "the rate is code, a new rate needs a redeploy" still holds. #17 is covered by this ticket.
- I kept the test order from `CLAUDE.md`: only unit tests went into the failing-tests commit;
  the integration tests were an uncommitted checklist, committed after the code. I rejected
  recording this as a process change — the process stays as it is.
- I wrote the first step myself (settings dict + `minimum_wage_on`); the reverse-sorted start
  dates are my idea and stayed in the code. I fixed the imports, but my changes were never
  saved: VS Code has no auto-save by default (PyCharm saves by itself), so the tests kept
  showing the old error. Then I said "not today" and went back to the usual practice: AI
  wrote the rest.
- I accepted all 8 spec recommendations: they matched what I wanted. We spent a lot of time
  on preparation, so most of the suggestions already matched my expectations.
- I asked for the walkthrough of the files and the Django flow, and for the `get_queryset`
  explanation in my defense notes.
- I checked every step by hand in the browser: the menu links, the empty "My jobs", form
  errors (13.00 €, yesterday, 14.00 € in 2027), posting, editing, cancelling, another
  employer's job → 404, an employer without a profile → the profile form, and the phone view.
  After the mockup changes I checked both pages at phone and laptop width; the layout fixes
  above came from that.
- I noticed that an employer finds their own jobs by address, not district; I left it for
  #20 (idea posted there).

**Learned:**
- How a request goes through middleware → URL → view → form → template, and where our hooks
  are.
- Why `get_queryset()` gives a 404 for another employer's job instead of an `if`.
- How Tailwind's `sm:` classes give one layout on a phone and another from 640 px.

## 2026-10-12 · #122 Save the UI mockups in the repo and check them before each spec

**Task given to AI:** keep the UI mockup from #15 in the project, so that tickets this sprint
can be compared with it before the implementation — better, before the spec.

**AI helped:**
- Offered the options (PNG + index page, PNG + HTML, only a link in the plan; a new ticket
  now or Docs sync #95) and created #122 in M3 after I chose.
- Wrote the failing tests (every screen in the README exists, every PNG is listed, phone
  proportions), took the 8 screens out of the private canvas and rendered them with Playwright
  as PNG, wrote `docs/mockups/README.md` (screen → tickets, "Decided differently" table; laid
  out as two tables of 4 screens, 180 px wide) and added the "compare before the spec" step to
  the ticket workflow in `CLAUDE.md`.
- Searched the history when I asked about the screen width: the project's phone width is
  360 px (`docs/TESTING.md`, the E2E tests, the header in #103).

**AI failed:**
- It used 390 px — the design tool's default — for the phone checks in #16 and in a comment on
  #30, although the project already checks phones at 360 px. Found when I asked why 390 × 844.
  Fixed: a line in the mockup README, the #30 comment edited.
- The same search showed a promise from #14 that #16 missed: the employer flow on a phone was
  to be checked "in the ticket where employers create jobs". Moved to the E2E ticket #21.

**My part:**
- My idea: keep the mockup in the repo and compare a ticket's screens with it before the spec.
  In #16 the differences were found only after the merge and had to be fixed afterwards.
- I chose PNG with an index page and a separate ticket now, so #18–#20 can use it this sprint.
- I asked why the screens are 390 × 844 and remembered that earlier tickets used a smaller
  phone; that is how the 360 px mismatch and the #14 promise came out.
- I opened `docs/mockups/README.md` on GitHub: the screens were shown full size, one under
  another. AI put them into two tables of 4 screens, 180 px wide.

**Learned:**
- CSS pixels vs physical pixels: why an iPhone with 1170 px reports 390 to a web page.
- Why a mockup and a test check can use different widths: the mockup shows the plan, the
  checks use the narrowest phone we support (360 px).

## 2026-10-16 · #18 Job list with filters: date, job type, district

**Task given to AI:** do #18 in two iterations — first the list, then the filters — and use it
for the Week 6 worksheet (feature iteration, trade-offs with AI). At each fork AI names the
question, I say first what matters to me, then AI gives options. I write the logic from a task
and hints; AI writes the spec and the tests and tidies docstrings and formatting.

**AI helped:**
- Spec `docs/specs/job-list.md` (R1–R21, D1–D13) and failing unit tests, then integration tests;
  every test file mutation-checked (removing `.open()`, `.upcoming()`, `{% querystring %}` or
  going back to `_form_field.html` turns its test red).
- Prototypes rendered with Playwright: two filter layouts at 360 px, the laptop layout at
  1280 px, the longest district name; measured that the "Needs N workers" badge (146–199 px
  across languages) does not fit next to the date (about 130 px free).
- An HTMX experiment for the filters (not committed) that showed its real cost and a bug.
- Explained how `ListView` builds the context (`get_queryset()` before `get_context_data()`,
  `context_object_name`, `paginate_by`), with links into Django's source; a VS Code debug
  config; 50 seed jobs in my local database to check paging.
- A review of the spec against the code, the Docs sync comments for #95, and issue #125.

**AI failed:**
- Step 1 came with the finished `upcoming()` code, so "I write the logic" became copying. I
  pointed it out; from then on only tasks, hints and fill-in-the-blanks.
- It assumed workers look for jobs on the building site with a slow connection; I corrected
  it ("people work there, they don't look for side jobs").
- Small wrong claims, each corrected: `badge-primary` is orange (it is navy, orange is
  `badge-accent`); the home page change would mean rewriting many tests (it did not);
  `--noreload` in the debug config also stopped templates from reloading.
- During the mutation checks its revert command (`git checkout jobs/`) also wiped the new,
  uncommitted integration tests; it noticed, restored them and redid the checks.
- Two page-link tests checked for the word "Next" anywhere and broke when the "Next 7 days"
  filter came; narrowed to the link itself.

**My part:**
- I chose #18 instead of #91 for the worksheet: I wanted to build features this sprint.
- My idea: the job list is the home page (AI first suggested a landing page with a button).
- After looking in the browser: the district on its own line, cut with "…" (D8); I rejected
  the badge next to the time — "the template still has spacing, there is nowhere to put it".
- Filters: I chose a plain GET form over HTMX (D9). My criteria: simple code, the map coming
  in #42, the "Back" button; the experiment showed the cost. My condition: the filter lives in
  one place, a form (D10). Layout A with the button next to the district (D11), "next 7 / 30
  days from today" (D12), on laptops the filters in a left column from `lg`, sticky — "workers
  will hardly use tablets" (D13); two cards per row not taken.
- I wrote the logic: `upcoming()`, `end_time`, `JobListView`, `JobFilterForm`; found with the
  debugger why a guest breaks `request.user.jobs`. I asked AI to finish the templates after my
  draft: templates are UI, and I did not want to spend long on it. I almost finished the first
  one myself to see how it works; what was left was spacing and layout.
- After AI's spec review I decided not to change the spec: a change for the sake of a change
  is not needed.
- My ideas for later: section comments in tests name the ticket and the spec (done for #18,
  Docs sync for the rest); `@override` on overridden methods (#125, not for `__init__` /
  `__str__`, no new tool).
- Checked by hand at 360 px and on my laptop: paging with the seed jobs, filters, "Back".

**Learned:**
- I wrote the feature myself, and my goal was to understand how the Django framework is built.
  Now I understand how the view, the form, the model and the template depend on each other.
- Why an invalid form still has `cleaned_data` for its valid fields.
- How `jobs` gets from `get_queryset()` through `get_context_data()` into the template.

## 2026-10-16 · #125 Mark overridden methods with @override

**Task given to AI:** mark every method that overrides a parent method with `@override` from
`typing` and write the rule into `CLAUDE.md`. The ticket was my idea from #18, where VS Code's
auto-import picked `django.utils.translation.override` and broke the job list.

**AI helped:**
- A script that walked every class's MRO and listed the 20 methods that really override a
  parent one. It showed two groups the rule "overrides a parent" does not cover: mixin methods
  (they override only in the view they are mixed into) and methods Django finds by name
  (`get`/`post` on `View`, `clean_<field>`).
- After I placed the marks, a second script compared them with the MRO: 3 missing, 0 extra.
- Found why 2 theme tests failed locally: the CSS command in `CLAUDE.md` builds without
  `--minify`, the tests expect CI's minified CSS (posted to #95).
- The rule text in `CLAUDE.md`, ruff clean-up, the defense notes with the MRO diagram.

**AI failed:**
- In my defense notes it wrote that the `typing` docs show `@override` under `@classmethod`;
  they do not. It noticed and replaced it with what our check actually showed.

**My part:**
- Following the #18 rule, I named my criterion before seeing options: "I want to see where the
  framework methods are and where ours are, so the code is easy to read". With it I chose
  option B (strict overrides + mixin methods), not C (everything Django calls): `@override` on
  `get` would be untrue, `View` has no such method.
- I rejected the test from the ticket: "your analysis is enough, we just need a rule for the
  future: if a method is overridden, it gets the tag".
- I placed all 20 marks and imports myself from the list; the check found 3 I had missed in
  `jobs/views.py`, and I added them.

**Learned:**
- How Python finds a method through the MRO, and why a mixin method is an override only in the
  combined view.
- Why `django.utils.translation.override` as a decorator failed with "missing 'func'": it is a
  class that switches the language, so it replaced my method with an object.

## 2026-10-17 · #64 Job photos: upload up to 5, resize, strip EXIF, Cloudflare R2 storage

**Task given to AI:** job photos from the ticket: up to 5 per job, checked, resized, EXIF
removed, stored outside the Render disk. I asked to do it in iterations in one branch (rule
from #18).

**AI helped:**
- Found two blockers before the spec: the job detail page (#19) does not exist yet, and R2
  needs a payment card; compared Supabase Storage and Backblaze B2 as free S3-compatible
  options.
- Offered each fork as a table "option → cost" (look, code, mockup, what breaks) without a
  recommendation until I named my criteria.
- Spec in four iterations (`docs/specs/job-photos.md`, D1–D33), failing tests first in each,
  then the code: `prepare_photo()` (real format, 5 MB, pixel limit, rotate by EXIF, 1600 px,
  JPEG without EXIF), `JobPhoto` with a 300 px thumbnail, a `post_delete` signal that deletes
  both files after the commit, the photo block on the edit page, `prefetch_related` on the
  list, Supabase via `django-storages`.
- Pointed out a trap I would not have seen: deleting EXIF without rotating first leaves portrait
  photos sideways.
- Experiments before deciding: screenshots at 360 px in light and dark theme of the edit page and
  of three placeholder icons (hard hat, bricks, traffic cone) on the real job list.
- A script for the manual check against the real Supabase bucket; Docs sync comments, PR,
  defense notes.

**AI failed:**
- Its admin inline relied on `max_num = 5`, which only hides rows: a hand-made POST saved 6
  photos. Its own integration test found it (fixed with `validate_max`).
- It wrote `"querystring_auth": False`, which has no effect next to `custom_domain`; a surviving
  mutant showed it, the line was removed.
- It put the `file-input` class in `forms.py`, which Tailwind does not read, so the field had no
  style; found while checking why tests failed (`@source "../*/forms.py"` added).
- Its mutation runs had two false signals: a stale `.pyc` made 5 mutants point at the wrong
  test, and one mutant changed nothing. It reran them correctly. In the PR it first wrote "51
  mutants, all caught" and corrected it to 49.

**My part:**
- My criteria for every fork: simple code, ease of use, the mockups are drafts, a little
  JavaScript is fine, a job may have no photos.
- D1: "first the photo support, the page comes later" — photos on the detail page moved to #19.
- I checked R2 in my Cloudflare account: it asks for a card, so I chose Supabase Storage.
- Photo upload: from the options I picked "after Publish", and my own idea was that the photo
  part appears under the form after saving instead of on a new page. My idea: a line on "Post a
  job" that photos come after publishing.
- After looking at the built page I found "Save job" confusing and "Add photos" in a third
  colour; I chose rename + headings + jump to the photos + an inactive save button, the same
  colour for both buttons, and removed the "Edit job" title myself.
- Thumbnails: I chose a small copy at upload, not the cheaper `loading="lazy"` the AI leaned to,
  because of traffic and the limits of the free plans. Placeholder: I asked for "something from
  construction" instead of the landscape and picked the hard hat from the screenshots.
- Production: a public bucket, because the job list is public anyway and fixed addresses let the
  browser cache photos, which saves the free traffic; a missing variable stops the server. The
  question "a house number or a face on a photo" I postponed to #19: in my view it is not part
  of this ticket's feature.
- Process: the spec as its own commit, as in #18, with the iteration in the message.
- By hand: created the bucket and the keys in Supabase and the six variables in Render. The
  manual upload ran with the key meant for Render, so I deleted it and made a new one.

**Learned:**
- How Django's `STORAGES` setting lets the same code write to `media/`, to memory in tests or to
  Supabase.
- Why a `post_delete` signal and not a `delete()` method deletes files on a cascade.
- How to set up S3 access in Supabase (bucket, endpoint, region, access keys) and connect it to
  Django with `django-storages`.

## 2026-10-17 · #113 Theme tests pass only with minified CSS

**Task given to AI:** fix the theme tests so they give the same result for `app.css` built
with and without `--minify`. The decision to fix the test, not the build command, was already
mine (#94, written in the issue).

**AI helped:**
- Reproduced the bug first: on the dev build two theme tests failed, and the third
  (`"[data-theme=light]" not in css`) passed whatever the CSS contained.
- Compared three ways as a table with their cost: normalise the CSS once, make every regex
  tolerant, build the CSS twice inside the test.
- Wrote `normalise_css()` (no whitespace, no quotes, no `;` before `}`) and unit tests for it
  in `tests/test_theme_css_format.py`, with the CSS samples checked against the real
  `--minify` and `--watch` output; that check found the dropped `;`, which the issue did not
  mention.
- Mutation-checked every test with both builds: switching off the light default, the dark
  preference or `themes: false` fails exactly its own test; removing a step of the helper
  fails the unit tests.

**AI failed:**
- In one mutation run it forgot to rebuild `app.css` after restoring `input.css`, so an
  unrelated test failed; it explained the cause and reran after a rebuild.

**My part:**
- I named my criterion for the fork, "simplicity", and chose option A (normalise once): these
  are tests that test tests, there is no reason to make them complicated.
- By hand: ran the theme tests on my own dev build and with `--minify`, and checked the PR.

**Learned:**
- Why a `not in` check needs a mutation check: with a wrong pattern it passes forever.
- Why a test should check what the browser gets, not how a file is formatted.

## 2026-10-18 · #19 Job detail page

**Task given to AI:** build the job detail page: full job information, the exact address hidden
until an application is accepted, an "Apply" button for workers, and the job photos with the
hard-hat placeholder (moved here from #64). The ticket was blocked only by #15, which is done;
the application itself (#22) and revealing contacts (#25) do not exist yet.

**AI helped:**
- Compared the mockup `job-detail.png` with what exists and turned every difference into a spec
  decision (`docs/specs/job-detail.md`, D1–D11, two iterations), with 4 defense questions at the
  start.
- For three forks (closed jobs, carousel, "Apply" before #22) asked my criteria first, then gave
  option tables with their cost: four carousel options, three "Apply" options.
- Wrote 35 integration tests and 6 unit tests first and committed them failing, then the code:
  `JobDetailView` with `select_related`, `show_address` decided in the view,
  `Job.accepts_applications`, a POST-only stub `JobApplyView` with a role check, a scroll-snap
  carousel with ~8 lines of JS.
- Mutation-checked every new test (12 mutations) and took screenshots at 360 px in both themes
  after each iteration; ran small uncommitted experiments for every look I had to choose
  (badge fills, placeholder size and colour) and showed them side by side.
- Checked in a real browser that the "‹ ›" buttons scroll by exactly one photo.

**AI failed:**
- Put `prefetch_related("photos")` into the spec and the view without need: on a one-job page
  `{% with %}` already reads the photos once. Its own mutation check found it (removing it
  changed nothing); it removed the line and corrected R19.
- Changed two acceptance criteria in the spec while writing tests but named only one; I noticed
  the second in the diff.
- Its first job-card link split the text "Demolition · Sun 25 Oct", which an old #16 test checks;
  the full test run found it and the whole title became the link.
- The first layout had problems only visible on screenshots: the company name twice, an
  invisible grey "Cancelled" badge, "Needs 3 workers" on a cancelled job, "(8 h)" alone on a line.

**My part:**
- My criteria for the forks: a closed job keeps its page with a status ("if it disappears it
  would be strange"); I wanted a carousel if it is not too complex; "Apply" should keep me on the
  page with a message, and only if that is cheap to remove later. The other defaults (address
  only for the owner, can_apply in #22, the card title as the link) were what I had planned from
  the start.
- Asked how "Filled" and "Done" look; I first wanted different colours, then agreed they mean
  the same to a worker, and asked for a neutral fill. From the experiments I chose the soft fill
  `bg-base-content/10`: in the light theme like `bg-base-300`, in the dark like `badge-neutral`.
- Found by looking at the screenshots that the no-photo placeholder took the whole first screen,
  so the description was not visible and it was not clear the page scrolls; then that it blended
  with the background. Chose the low strip over a small square, and the same soft fill.
- Process: the spec fix went into the spec commit and the tests into their own; the badge fill
  as a separate commit because "it is not a fix but a change"; the note for #22 posted on #22,
  not in the Docs sync.
- By hand: I kept the dev server running and watched every change live on a laptop and a phone
  width — the screenshots help, but live is clearer. I read every commit; small commits made the
  changes easy to review.

**Learned:**
- Why the address rule lives in the view and not the template: one place to test, and #25
  changes one line.
- The difference between `select_related` (a JOIN, one query) and `prefetch_related` (a second
  query matched in Python), and why the second pays off on a list but not on a one-job page.

## 2026-10-19 · #21 E2E tests (Playwright) and coverage review for M3

**Task given to AI:** E2E tests for the main M3 flows (post a job with the minimum-wage error,
list with filters, detail page, edit, cancel), a coverage review of `jobs/`, the long-name check
on a 360 px phone from #11/#12, and Playwright traces of failed E2E tests in CI. The comment on
the issue from #14 asked for the employer flow on a phone, not a laptop.

**AI helped:**
- Read the coverage report and sorted the gaps: an RGBA / palette PNG never reached the RGB
  conversion (a real 500 on upload), two untested refusals (picture over twice Pillow's limit,
  cut-off JPEG) and a dead `else` in `JobFilterForm.filter()`; 4 defense questions at the start.
- Planned the ticket as 5 iterations in the issue and wrote 2 E2E flows on a 360 px phone
  (employer: wage error, photo upload through `<input type=file>`, "Save changes" off until a
  change, "Leave page?" dialog, cancel; worker: filters, hidden address, carousel buttons,
  "Log in to apply" back to the same job), 2 long-name E2E tests and 3 photo unit tests.
- Mutation-checked every new test: 19 mutations, all caught, among them three that only a
  browser sees (no `preventDefault`, Save never disabled, no `enctype`).
- Added `--tracing retain-on-failure` and the `playwright-traces` artifact to CI, and proved it
  with a deliberately broken commit and its revert in the draft PR.
- Showed me how to open the Allure report of a PR (an artifact that needs a local HTTP server)
  and opened the failed test's trace in the Playwright trace viewer.

**AI failed:**
- Its first worker E2E test used jobs "today + 7", outside "Next 7 days" (today + 6, #18 D12);
  the test failed with "0 open", the data was fixed, the filter was right.
- While mutation-checking `jobs/forms.py` it restored the file with `git checkout`, which also
  threw away its own uncommitted simplification there; `git diff --stat` showed one file instead
  of two and it redid the edit.
- Its revert of the broken CI commit failed silently (the output was cut by `| tail`), then
  `git commit --amend` renamed the broken commit to "Revert …". The push was rejected
  (non-fast-forward), so nothing wrong reached GitHub; it reset to the remote and reverted again.
- Its #19 note in #95 said the carousel E2E would need `page.route()` for the photos; it did
  not. It posted a correction.
- The first palette PNG test kept transparency and caused a Pillow warning; the test picture
  was simplified.

**My part:**
- Chose to prove the CI traces with a red run (option A): "I didn't really want red tests in
  the history, but on the other hand it shows that everything works."
- Accepted the plan of 5 iterations because each has only a few changes, so the commits are
  easier to read; the shared helpers so the E2E files do not duplicate code; removing the dead
  branch because a branch whose condition can never be true is unnecessary, and the code looks
  simpler without it.
- Considered the Page Object pattern for the E2E tests, but decided it is too much for 8 tests.
- Asked why the Allure report is missing for a draft PR; it turned out to be only an artifact
  that does not open from disk, which became a Docs sync item for `docs/TESTING.md`.
- Decided to tick "Bugs found …" with the note "none found" instead of leaving it open.
- By hand: opened the Allure report of #131 and the failed test's trace in the trace viewer, to
  see how they look and what can be inspected there.

**Learned:**
- Why 100 % coverage still missed the RGBA PNG: coverage shows which lines ran, not which cases
  were checked; the only PNG test used a plain RGB picture.
- What a Playwright trace records (a snapshot per step, clicks, network, console) and why it
  matters for a failure that happens only in CI.

## 2026-10-19 · #95 Docs sync — M3

**Task given to AI:** run `/sprint-docs` for M3: handle the 43 comments collected in #95,
check `docs/PLAN.md`, `CLAUDE.md`, `docs/SECURITY.md`, `docs/TESTING.md` and
`docs/mockups/README.md` against the board and the code, and catch up on the "built"
screenshots of the M3 screens (decided in #19).

**AI helped:** drafted a table "comment → proposal → why" for all 43 comments plus before →
after per doc. It checked the docs against reality, not only against the comments, and found
five things nobody had posted: #22/#23 were in milestone M3 but Sprint M4 and #20 had moved to
M4, so PLAN.md and the board disagreed (89 issues, not 84); "Playwright traces stay local"
had become false since #21; photos are loaded straight from Supabase, so Supabase sees
visitors' IPs, against "No CDN"; and #64's title still said R2. It grepped all 32 test and
function names in the new `SECURITY.md` rows and compared every milestone list in PLAN.md
with `gh issue list` with a script (all 8 match). After my answers it created #132 and #133,
moved #22, #23, #124 to M4, renamed #64, made 6 commits, and posted one reply per comment
with its commit or issue. It also wrote a Playwright script that takes the four built
screenshots with made-up data.

**AI failed:** the first built screenshots had broken photos (`live_server` does not serve
uploads, which `docs/TESTING.md` already said) and a job type written as its key "cleanup",
which is not in `Skill`. Both were found when it looked at the screenshots, before I saw
them; it fixed them with `page.route()` and `site_cleaning` and took them again.

**My part:**
- #22 and #23 go back to M4: "M3 is closed". #124 logging also goes to M4, not M7: "the
  earlier the logs, the better".
- House numbers or faces on photos: of three options with their cost (upload hint, private
  bucket, only a known limitation) I chose simplicity at this stage — only the limitation.
- I kept the screenshot script in the repo (`tests/e2e/built_screenshots.py`), against the
  recommendation to keep it outside: so every later ticket takes the screenshots the same
  way, and the script is there to show at the defense.
- I accepted the small defaults (#132 in M8, #133 in M4, renaming #64, not cleaning empty
  filter values): they were small, and they matched what I wanted.

**Learned:**
- Why a doc has to be checked against the code and the board, not only against notes: two
  rows of `SECURITY.md` had become false without anyone noticing.
- Why one overwritten screenshot file plus git history beats a folder of versions.

## 2026-10-19 · #124 Application logging: key events in Render's logs, without personal data

**Task given to AI:** add a `LOGGING` config and log key events (registration, failed login,
job created / cancelled) to stdout for Render's Logs tab, with user ids only, never an email.
Django's built-in `logging`, no new dependency.

**AI helped:** explained loggers, levels, handlers and formatters with a Mermaid diagram of
how a record travels to Render. Before writing tests it read Django's `DEFAULT_LOGGING` and
found that 500 errors never reached Render's logs: Django prints them only with DEBUG on and
mails them to `ADMINS`, which is empty. It wrote 17 tests (settings, caplog for each event,
"the email is nowhere in the log text") and the code: `accounts/signals.py` for the
`user_login_failed` signal, connected in `AccountsConfig.ready()`, so `/admin/` logins count
too. It mutation-checked every guarded line. It looked up Render's log limits in Render's
docs (7 days, 6,000 lines per minute, HTTP request logs only on Pro, how `level` is detected
not documented), created #135 and posted five Docs sync comments in #96.

**AI failed:**
- While undoing mutants with `git checkout -- <file>` it wiped its own uncommitted
  implementation in five files. This pitfall from #21 is already in `docs/TESTING.md`. It
  noticed from the file-change notices, said so, rewrote the code and redid every mutant,
  restoring from a backup copy instead.
- Its comment in `base.py` gave the wrong reason for the `"django"` entry. The mutation
  "remove it" left every test green: errors reach stdout through the root logger anyway.
  The entry only stops each error from being printed twice with DEBUG on. Comment fixed,
  test added.
- It did not foresee that configuring `"django"` resets its child loggers, so `runserver`'s
  request lines lost their time. I found that when I ran the server.

**My part:**
- Failed login: of two options with their cost I chose the signal over our own
  `LoginView.form_invalid`: the admin login matters more, and only the signal sees it.
- I ran `runserver` myself and went through every event. I noticed that request lines had
  lost their time. After AI's experiment with Django's own `django.server` format I saw two
  different line formats ("no level, and no time next to the warning"), so I chose the time
  in front of our format, locally only.
- I asked for DEBUG steps: SQL queries and how components talk to each other. My criteria:
  stay within the ticket and learn to see Django from inside. Then I asked: why a logger at
  all, if a toolbar shows everything? The answer (toolbar = local only, nothing kept; logs =
  live site, other people's requests) made AI drop its own "SQL to the terminal" option as
  a duplicate. The toolbar became #135, and I approved the dev dependency.
- I asked about Render's limits before finishing. This led to checking the docs and to two
  decisions: no gunicorn access log (its format starts with the IP), and check the `level`
  filter after the merge. *Correction (#96):* the access log was not off: Render turns it
  on by default, which the screenshot after the deploy showed; #137 turned it off and
  replaced it with our own request lines without the IP.
- I accepted moving "blocked login" to #91, the `unknown account` wording and calling the
  event tests integration tests: they matched what I wanted.

**Learned:**
- Why a logger's level is a threshold, not what it writes: DEBUG locally showed no DEBUG
  lines, because our code never calls `logger.debug()`.
- How a signal reaches our code without anyone calling it: `authenticate()` sends
  `user_login_failed`, and `ready()` imports the receiver so that `@receiver` runs.

## 2026-10-20 · #137 Gunicorn access log on Render: decide what request lines show

**Task given to AI:** decide what Render's request lines show. In #124 I assumed gunicorn's
access log was off, but Render turns it on by default: every request was a line with the
User-Agent, the Referer and the full path (a password reset token included), plus the health
check every 5 seconds. The issue asked for a spec decision (keep, own format, or off; a light
health check path or not), `GUNICORN_CMD_ARGS` set in `render.yaml`, and a test for it.

**AI helped:**
- Explained the request path (browser → Render's proxy → gunicorn → Django), what an access
  log line holds field by field, and why our `LOGGING` never saw it: gunicorn is another
  program.
- Showed the options as tables with their cost, then compared B (gunicorn's format + our own
  logger class) and C (a Django middleware) in detail with code sketches.
- Wrote the spec `docs/specs/request-logging.md` (D1–D8), 12 failing tests, then
  `RequestLogMiddleware`: `GET /jobs/42/ 200 35ms`, no query string, the reset link as its URL
  pattern, no line for Render's health check or static files, production only.
- The `render.yaml` test parses `GUNICORN_CMD_ARGS` with gunicorn's own argument parser, so it
  checks what gunicorn will understand, not a string.
- Mutation-checked every test (10 mutations) and ran real gunicorn with production settings
  and `curl` before the commit.

**AI failed:**
- The first implementation took the URL from `request.resolver_match`, which Django sets only
  when the request reaches the view. Its own gunicorn run showed
  `GET /accounts/reset/MQ/abc123-secrettoken/ 400`: a token in the log. The same happens when
  `OnboardingMiddleware` redirects a user without a role. No test caught it; fixed with
  `resolve()` and a test that showed the real token before the fix.
- The format test passed without the `ms` (`removesuffix` does nothing when the suffix is
  missing); a mutation found it, now `re.fullmatch`.
- Its local check instructions ran `collectstatic` before switching to production settings, so
  my run gave 500 (no static manifest). It also predicted 302 for a made-up reset token; Django
  answers 200 ("invalid link").

**My part:**
- My criteria for the decision: informative logs without extra lines, the health check out of
  the logs, no personal data, and above all no password reset token.
- The health check idea is mine: Render keeps checking `/` with the database, only its lines
  are not logged (H3). AI had recommended a separate `/health/` page without the database; I
  kept `/` because the check then covers the database too.
- I asked for a detailed comparison of B and C before choosing C: the same line format as our
  events from #124, and it is tested with Django's test client.
- Agreed to record Django's own `django.request` 500 line (which holds the token if the reset
  page crashes) as a limitation instead of filtering it: it is a rare case, and only I have
  access to Render's logs.
- I asked why the log lines have two formats. gunicorn's startup lines keep their own format:
  "if there are few of them and only at startup, we leave it; no tickets, there are too many
  already — I need to spend more time on features."
- By hand: ran gunicorn locally with the arguments from `render.yaml` and production settings,
  sent `curl` requests (browser, `Render/1.0`, query string, reset link, static file, 404) and
  checked every line. The check on Render's logs follows after the merge.

**Learned:**
- Which program writes which log line: gunicorn writes its own (startup, and the access log
  if it is on), Django writes ours through `LOGGING`.
- Why a middleware that answers early leaves `request.resolver_match` empty: Django matches
  the URL only at the end of the middleware chain, right before the view.

## 2026-10-20 · #135 Django Debug Toolbar for local development

**Task given to AI:** set up Django Debug Toolbar for local development only: a dev
dependency, configured in `config/settings/local.py`, shown with DEBUG on and for 127.0.0.1,
not loaded by the tests and never on Render.

**AI helped:**
- Explained where the toolbar plugs into Django: an app (its templates and static files), a
  middleware that injects the panel into the finished HTML, and the `/__debug__/` URLs.
- Found the trap before writing code: pytest loads the same `local.py`, and pytest-django
  switches DEBUG off only after the settings are loaded, so `if DEBUG:` would not keep the
  toolbar out of the tests. Checked in pytest's source that `PYTEST_VERSION` is set at the
  very start of `main()`.
- Read the toolbar's source: `debug_toolbar_urls()` returns nothing with DEBUG off, and the
  package has its own system check against running in tests.
- Wrote unit tests (which settings load it) and integration tests (the toolbar on a page with
  DEBUG on, gone with DEBUG off, `urls.py` loading without the package as on Render).
- Mutation-checked the code (6 mutations) and ran `runserver` with DEBUG on and off.

**AI failed:**
- The first test for `urls.py` did not catch the removal of the `apps.is_installed` check:
  with DEBUG off the toolbar adds no URLs anyway. A mutation found it. The new test hides the
  package through `sys.modules`, as on Render, and fails without the check.
- The toolbar's docs recipe (`if not settings.TESTING:` in `urls.py`) does not fit our split
  settings: `production.py` has no `TESTING`, and the import would stop the server. AI noticed
  this and used `apps.is_installed("debug_toolbar")` instead.

**My part:**
- Of the two ways to keep the toolbar out of the tests, I chose the one from the toolbar's docs
  (`PYTEST_VERSION` in `local.py`) over a separate `config/settings/test.py`: it is the
  official way, and it needs fewer files.
- Agreed not to edit `docs/TESTING.md` in this ticket. Following the CLAUDE.md rule, the change
  is proposed in #96 and the "Done when…" item was edited.
- By hand: opened `runserver` with the toolbar, went through every panel, clicked through the
  site and looked at what each panel shows.

**Learned:**
- Why a middleware can change a page after the view has built it: it wraps the whole request,
  so it gets the finished response back and can add the panel before `</body>`.
- Why a check in settings does not help under pytest: the settings are loaded before
  pytest-django switches DEBUG off, so `local.py` checks the `PYTEST_VERSION` variable instead.

## 2026-10-20 · #22 Apply to job (worker) with message and number of workers

**Task given to AI:** replace the "Apply" stub from #19 with real applications: a worker
sends a short message and the number of people they bring (up to the team size). Context: the
notes in the issue from #94 (use `User.can_apply()`, link to the worker profile) and from #19
(also check `job.accepts_applications`), the mockup `docs/mockups/job-detail.png`.

**AI helped:**
- Compared the ticket with the mockup and the later tickets (#23–#26), and wrote the spec
  `docs/specs/application.md` (D1–D10) before the tests.
- Showed the choice "where does the form live" as a table of three options with their costs
  (on the job page, a separate page, HTMX).
- Explained the request path layer by layer: model → migration → form → view → template, and
  which rule belongs in which layer (browser, form, view, database).
- Wrote unit tests (model constraints, form limits) and integration tests (the view, the job
  page in every state, the log line), then the code. `JobApplyView` inherits `JobDetailView`,
  so a form with errors comes back on the same job page.
- Mutation-checked every new test with a script (32 mutations, all caught), took screenshots
  at 360 px in both themes.

**AI failed:**
- Proposed to commit the spec and the failing tests together. I pointed out that we always
  commit the spec separately; AI checked the git history and split them.
- In the spec the message was a `TextField`, which has no length limit in PostgreSQL; only
  the form knew about 500 characters. Changed after my question (see My part).
- Checked `accepts_applications` twice: in the view and in the template around the form. A
  mutation survived and showed that the view check did nothing; it was removed.
- Did not update the E2E test from #21, which still expected the stub's message; the full test
  run found it. Then the URL check failed too: the browser keeps the form's `#apply` after the
  redirect. AI did not expect that.

**My part:**
- For the form I gave my criteria first: easy to use on a phone and less code. Then I chose
  option A, the form on the job page with a normal POST, over a separate page and HTMX.
- I asked whether a message over 500 characters is stopped in the browser and also checked on
  the server, because a limit only in the browser is easy to get around (devtools, curl). This
  led to three levels: `maxlength` in the browser, the form validator, and `varchar(500)` in
  the database (`CharField` instead of `TextField`).
- I noticed that the spec and the tests were proposed as one commit, while we always committed
  them separately.
- I accepted the defaults a–h (optional message, number field, one application per job,
  profile link, "You applied", checks in the view, ids-only log): they matched what I wanted,
  and there was little to decide in them.
- Approved the "Done when…" edit: "≤ team size and ≤ workers needed".
- By hand: ran the app locally and went through every state as an employer and a worker (no
  profile, the form, the browser limits, sending, "You applied", F5 does not send again).

**Learned:**
- Why a rule like "one application per job" needs the database and not only the view: two
  requests at the same instant both pass the view's check, only the unique constraint stops
  the second.
- Why a form with errors is rendered and a valid one redirected (Post/Redirect/Get): the
  rendered page keeps the typed values and the errors, the redirect makes F5 safe.

## 2026-10-28 · #23 Employer views applications per job

**Task given to AI:** Show an employer the applications to their job (worker name, team size,
skills, legal status, message), only to the job's owner, with a link to each worker's
profile. Context: the "My jobs" mockup, #22's `Application` model, and the later tickets
#20, #24, #25, #38.

**AI helped:**
- Compared the ticket with the mockup and wrote the spec `docs/specs/applications-list.md`
  before the tests. Showed the two real choices (where the list lives; who may open a
  worker's profile) as tables with their costs and what later tickets would have to redo.
- Built two iterations with tests first: a separate applications page, then the worker page
  `/accounts/workers/<pk>/` (only for an employer the worker applied to, 404 for others).
- Explained the reasons behind the data: work permit and legal status are what an employer
  must check by law; phone and email only after acceptance (#25).
- Ran quick experiments without commits and showed screenshots: the mockup layout, three
  avatar colours, the job page with a short block vs. the full list.
- When I moved the list onto the job page, kept the old version on a local branch, rewrote
  the tests and the spec, and split the work into tests → code commits again.
- Mutation-checked every new test; added a built screenshot of the owner's job page.

**AI failed:**
- Two mutations survived: without `.distinct()` a worker who applied to two of my jobs gives
  a 500 error, and a worker without a profile gives a 500 too. Two tests were added.
- Edited files with shell scripts, so VS Code showed me no diffs; I could not see the new
  files until I refreshed. Afterwards it used the Edit tool.
- The worker page repeated the name in the title and in the card; the grey "no skill" badge
  disappeared on its background. Both found on screenshots.
- The first initials rule (first two words) gave "MD" for "Maria del Carmen López"; found
  after my question.
- Proposed 5 commits after the experiment mixed code and tests; after my question it found a
  way with 3. Wrote the spec in third person ("the student decided").
- While preparing the commits it unstaged a file by mistake and had to rebuild it.

**My part:**
- Chose a separate applications page and the worker page only for employers the worker
  applied to (my criteria: easy on a phone, nothing to redo later, less code), and two
  iterations instead of one after asking why there was only one.
- After using both pages on my local server, I joined them: the separate page was not handy
  and the job page showed the employer things they do not need. So the owner sees the list on
  the job page instead of the company card. AI recommended a short "Applications (N)" block
  with a button instead.
- My own ideas: the mockup's layout with avatars; only the job's own skill on an application
  instead of all skills; the same badge for "has it" and "doesn't have it", only colour and
  sign differ; "← My jobs" instead of "← Jobs" for the owner; no "Applications" link on "My
  jobs".
- Kept the avatar colour primary: AI's three variants did not fit the rest of the design.
- Asked what initials do with one-word and five-word names; asked why the employer needs the
  worker page at all, and kept it for #25 and #38.
- Moved three ideas to #20 (land on "My jobs" after login, photos and the application count
  on "My jobs") and left the "two crews of 4 for 5 places" case for #24.
- Asked that specs are written in my voice, not "the student decided".
- By hand: ran both versions on my local server and checked iteration 1 before its commit.

**Learned:**
- Why `select_related` keeps the query count the same for 1 or 10 applications: the worker
  and the profile come in the same SQL query with a JOIN, not one query per application.
- Why a queryset filter gives 404 for everyone who may not see a worker: `get_object()` looks
  the id up only among the workers who applied to my jobs, so nobody can walk through the ids.

## 2026-10-28 · #20 Employer dashboard "My jobs"

**Task given to AI:** turn "My jobs" into the employer's dashboard: jobs grouped by status,
the number of applications per job, quick links to edit and to the applications. Context: the
mockup `docs/mockups/my-jobs.png`, the decisions of #23 (the applications are on the job
page), and three ideas I had left on the issue: the address on the card, a photo thumbnail,
and landing on "My jobs" after login.

**AI helped:**
- Compared the mockup with the page and listed the differences before the spec; found that
  "My jobs" already existed since #16 and what was missing.
- Asked 4 defense questions at the start and, when I asked, answered them right away: N+1
  and `annotate(Count(...))`, grouping in the view vs. `{% regroup %}`, why another employer
  sees nothing (`request.user.jobs`), why the address is safe on my own page.
- Showed three ways to swipe between groups with their costs and recommended CSS scroll-snap,
  as the job page's photo carousel (#19): the swipe works without JavaScript.
- Ran an experiment without commits and showed screenshots at 360 px in both themes after
  each change I asked for; measured that the badge row fits 360 px (19 px to spare).
- Wrote the spec with two iterations, the failing tests (first checked against the stashed
  experiment, so I knew the tests were right), the code, and mutation-checked every new test:
  15 mutations in iteration 1 and 4 in iteration 2, all caught.
- Explained how Django's `LoginView` picks the page after login (`?next=` first, then
  `get_default_redirect_url()`), so overriding only that method keeps `?next=` and its safety
  check.

**AI failed:**
- The first layout wrapped "Cancel job" to its own line (links next to the photo); the
  `neutral` colour for Done almost disappeared in the dark theme; the badge row was 14 px too
  wide at 360 px. All found on screenshots or by measuring, before any commit.
- I found that the date broke in the middle ("Fri 30 / Oct"). AI's first fix kept the date
  whole but left the "·" at the edge of a line.
- Each iteration broke an E2E test from #16 / #21: the cancelled job's status moved from the
  card to the group badge, and after login "My jobs" has a second "Post a job" link. Found by
  running the whole suite; the tests were updated with a `story(20)` marker.
- The spec draft named the wrong E2E ticket (#121 instead of #28); AI caught it before the
  commit.

**My part:**
- Asked to get the answers to the defense questions first, before the decisions.
- My idea: groups as tabs that are swiped on a phone. After seeing them I asked for badges
  instead of tabs, filled with their status colour when active: it is clearer, and a colour
  is easier to find my way by.
- Chose the district only first, then changed it to the address and the district: only the
  employer sees this page, so the address is safe here.
- Kept my ideas from #23: the photo on the card and landing on "My jobs" after login (added
  to "Done when…").
- Asked for the date always on its own line, without the "·": it broke in the middle, and
  with short names it stayed on the same line; I wanted every card to look the same.
- Asked where else status badges are shown; decided to leave the grey ones on the job page
  for now, but to record it for later (D8, a comment in #96).
- Asked to commit the spec on its own, as the first commit, as in the earlier tickets.
- By hand: ran the app on my local server and went through the required steps (the PR's
  "How to test"), and read the spec before the tests.

**Learned:**
- Why `annotate(Count(...))` keeps the number of queries the same for 1 or 100 jobs: the
  database counts the applications of all jobs in one query with a JOIN and GROUP BY, instead
  of one query per card.
- How `LoginView` chooses the page after login: a safe `?next=` first, only then
  `get_default_redirect_url()`. Overriding only that method keeps Django's check of `?next=`,
  so there is no open redirect.

## 2026-10-29 · #24 Accept / reject application; job becomes "filled" when enough workers

**Task given to AI:** let the employer accept or reject applications, make the job "filled"
when enough workers are accepted and reject the remaining pending ones. Context: the mockups
`my-jobs.png` and `job-detail.png`, and #23's decision that the applications live on the job
page.

**AI helped:**
- Asked 4 defense questions at the start: the transaction and two clicks at once, POST
  instead of links, where the "filled" rule lives, how another employer is kept out.
- Showed three real forks as "option → cost" tables (a crew bigger than the places left,
  changing a decision, plain forms vs. HTMX) and recommended against my criteria.
- Wrote the spec with three iterations, failing tests before each one, and the code:
  `accept()` / `reject()` / `cancel()` on the model in one transaction with the job row
  locked (`select_for_update`), `annotate(Sum)` + `Coalesce` for "1 of 3 workers found"
  without extra queries, the apply form limited to the places left.
- Mutation-checked every new test: 68 mutations, all caught by the end.
- Explained why the worker's name in `confirm('…')` needs `|safe` before `|escapejs`
  (escaped once, for JavaScript; otherwise XSS or `&#x27;` in the dialog), with a test.
- Made screenshots at 360 px in both themes after every change I asked for, the built
  screenshot, six "Docs sync — M4" comments and the draft PR.

**AI failed:**
- After my decision D15 the spec still said "rejected" for the extra applications in R8 and
  five other places. I noticed it in R8.
- "Not working" on my local server after iteration 2: `runserver` restarted in the middle of
  saving several files and kept the old `views.py`. AI found it by comparing file times with
  the server process; a restart fixed it.
- The action was called "Remove" / `remove()`; after I renamed the button to "Cancel" AI kept
  `remove()` in the model and URL with a weak reason. I asked why, and everything was renamed.
- A test check (`">2 workers"`) could never fail because of a line break; AI caught it and used
  a regular expression.
- Screenshots twice showed grey buttons and bar: the CSS was not rebuilt after new classes.
- The iteration 3 commit first held only the tests: one `git add` failed on an old path. AI
  noticed and redid the two local commits before pushing.

**My part:**
- Chose to accept part of a crew automatically ("Accept 1 of 2"): maybe it is the only
  application. Choosing the number became a Stretch idea (#143).
- Chose that the employer can cancel an accepted worker, because a worker may drop out in the
  chat; "Withdraw" for the worker went to #26 as a comment.
- Chose plain POST forms over HTMX: simpler.
- Asked why the extra applications should be "rejected": nobody refused them, they were just
  not needed. So they got their own status "Job filled" and come back when the job opens
  again (D15), instead of AI's first default.
- After using it on my local server: asked for the status colours of the jobs on the
  badges, for the number of workers to stand out, for the compact box of the mockup, and to
  drop "Work permit confirmed" (the same on every application). Then asked why "1 of 2
  workers · crew of 10", "2 workers · crew of 10" and "2 of 3 workers" all looked different,
  and kept only the number of workers.
- Asked how an admin can remove the work permit; kept the red chip for that case.
- Renamed "Remove" to "Cancel", asked for a question before it (it can be tapped by
  mistake), then for the same before Reject, and for one name in the code too.
- By hand: ran the app on my local server after each iteration, found that iteration 2 did
  not show up, and went through accept, reject, cancel and the job filling.

**Learned:**
- Why `select_for_update` stops two clicks from accepting too many workers: the second
  request waits for the job row until the first one commits, then reads the new state.
- Why `SUM` needs `Coalesce` (no accepted workers gives NULL, not 0), and why the name in
  `confirm('…')` needs `|safe` before `|escapejs`: it is escaped once, for JavaScript.

## 2026-10-31 · #25 Reveal contacts to both sides after acceptance

**Task given to AI:** show phone and address to both sides only after an application is
accepted. Context: the mockup `my-applications.png` (a "Contact" box) and the comments #19,
#22 and #23 had left in the code ("revealed only after acceptance, #25").

**AI helped:**
- Checked first that no phone leaked yet (profile pages show it only to their owner) and
  asked 3 defense questions: why the rule is not only in the template, how a test proves
  the phone is *not* there, whether a seen phone can be taken back.
- Showed the application's states as a Mermaid diagram and walked through one example day
  ("the worker is late at 06:50", "payment question on Friday", "a month later") to find
  when contacts should disappear.
- Showed the forks as "option → cost" tables: what to reveal (A phone + email, B only
  the chat, C phone if given), and when a past job hides them.
- Wrote the spec (`docs/specs/contacts.md`), failing tests first, then the code: one rule
  `Application.shows_contacts` (accepted and the day the job ends is not over, Munich time,
  so a night shift keeps its contacts until the next day), `Job.cancel()` in one
  transaction with the job row locked, a `tel:` link, the hint under the phone field set in
  the form so there is no migration.
- Mutation-checked the new tests: 21 mutations, all caught.
- Wiped my local database (except the admin) and made test users and jobs for every case,
  plus 35 open jobs for the pagination.
- Screenshots at 360 px in both themes, the built screenshot, four "Docs sync — M4"
  comments and the draft PR.

**AI failed:**
- Put the employer's phone in the "You applied" card at the bottom of the page, far from
  the employer's name. I found it on my local server.
- Rebuilt the CSS while a class (`flex-row`) was missing from the templates, so the
  "You applied" card broke into a column. AI saw it on its own screenshot and rebuilt the
  CSS; the code was fine.
- The built-screenshot script retook all four screens; AI put back the three this ticket
  does not change, so only `job-applications.png` changed.

**My part:**
- My criterion: after a cancel nobody should see the data. My own rules from it: when a job
  is cancelled, its accepted workers become "Cancelled"; a job in the past hides the
  contacts too (from the next day, so a late worker can still call that morning).
- I asked to discuss it in more detail, and asked which data is hidden and whether the
  chat would be hidden too.
- My own idea: show no contacts at all and let both sides swap them in the chat. I dropped
  it myself: without a phone and without a chat (#35 is in M6) they could not reach each
  other. So I chose C (the phone only if given, never the email) and to remove the phone
  once the chat exists (Revisit when #35).
- Accepted Claude's small defaults (one rule on the model, the phone only in the
  application, the hint in the form): a small ticket, and they matched what I wanted.
- After looking at the page: asked why the employer's phone was at the bottom and not in
  the employer's block; it moved under "Contact person" (D7).
- Asked for fresh test data on my local server and checked by hand every case from the
  list: accept → the phone and address appear, a rejected and a cancelled worker see
  nothing, cancel the job → the contacts are gone, yesterday's job hides them, the night
  shift still shows them, an employer without a phone shows "not given", the pagination.

**Learned:**
- Why the rule compares today with the day the job *ends* and uses
  `timezone.localdate()`: the job's date and time are Munich time, and a night shift ends
  the next morning.
- Why hiding a phone is data minimisation and not deletion: the site stops showing it, but
  it cannot make anyone forget a number they have seen.

## 2026-11-01 · #26 Worker dashboard "My applications"

**Task given to AI:** a page where a worker sees all their own applications with status and
job details. Context: the mockup `my-applications.png`, a comment in the issue from #24
proposing a "Withdraw" button, and the rule from #25 for when contacts are shown.

**AI helped:**
- Compared the mockup with the app before the spec and asked 4 defense questions.
- Explained what a shared `{% include %}` is, with code for both pages, and moved
  "My jobs" onto one tab component `_status_tabs.html` that both dashboards use.
- Wrote the spec (`docs/specs/my-applications.md`) and built it in three iterations, each
  failing tests → code → spec notes:
  - "My applications" with tabs, a Contact box, `Job.is_over` and `Application.tab`;
  - "Withdraw" with a new status (migration 0007), the job row locked, a filled job
    opening again through `_reopen_job()`, now shared with the employer's "Cancel";
  - the employer's "Past" tab with `Job.tab`.
- Mutation-checked every new test: 67 mutations, all caught.
- Took screenshots at 360 px in both themes after each change, retook the built
  screenshots, posted six "Docs sync — M4" comments, opened the draft PR.

**AI failed:**
- Skipped the "option → cost" tables for the first three forks and only wrote down my
  answers. I asked where they were; AI showed them afterwards.
- The first card put the status badge next to the title: it took the width, the lines
  wrapped, and the card looked unlike "My jobs". I found it on my local server.
- Sorted yesterday's accepted job above tomorrow's; AI saw it on its own screenshot.
- Promised a "grey" for Withdrawn and Past: `badge-neutral` was dark blue and the loudest
  badge on the employer's card, `badge-ghost` had the card's own background and looked
  like plain text. Found on screenshots; now `bg-base-300`.
- Wrote "This application was already decided." for a refused withdraw, which is wrong
  after the job has started; fixed while writing the tests.
- One mutation counted as caught only because the whole file failed on a missing import;
  AI redid it properly. It also wrote one test that could catch nothing and removed it.

**My part:**
- Tabs: "like in #20". Withdraw: now, for every application still in play. My criterion:
  the employer must see what happened, and a worker who withdrew has withdrawn, so it is a
  status and not a deleted row.
- "Past": I rejected "any status": what happened happened, what did not fill just passed.
  So "Past" holds only what did not happen, the same on both sides. My own idea: a "Past"
  tab for the employer too (I remembered the cron problem; AI explained a computed tab
  needs none).
- Asked where the option tables were, and what a shared include is, before agreeing.
- The cards took too much space and looked unlike "My jobs", so I chose option A (photo +
  summary). I wanted status badges too: we tried them on both pages without a commit and
  I took them out. I left that decision for later, out of the spec at first, until I saw
  the finished cards.
- Asked why the header is taller for the employer; left it.
- My own idea: buttons in the colour of the status they lead to. Posted to #96; the
  badges and the greys are decided in that ticket.
- Accepted Claude's small defaults where I did not ask: they matched what I wanted.
- Checked every iteration by hand on my local server, as I always do.

**Learned:**
- How `{% include %}` with a template name in a variable lets two pages share the same
  tabs, each with its own card.
- Why a computed "Past" needs no cron while changing a status at a set time would.
- Why `withdraw()` locks the job and reads the status again: the employer may have
  decided in another tab in the meantime.

## 2026-11-02 · #27 Email notifications: new application, accepted / rejected

**Task given to AI:** send emails on key events: a new application to the employer,
accepted / rejected to the worker, in the user's language; console locally, "a real SMTP
provider" in production. An external service, so first check the providers: card, free
limits, EU region.

**AI helped:**
- Checked the providers before the spec and found two problems the ticket did not know:
  Render's free plan blocks the SMTP ports since 2025-09-26, and without our own domain
  Gmail and Yahoo require an authenticated sender. Compared Brevo and Mailjet (both free,
  EU, no card).
- Walked me step by step through the Gmail mailbox, Brevo, the sender check and the API
  key. It checked the key with a call that printed only the HTTP status, never the key.
- Wrote the spec (`docs/specs/notifications.md`, D1–D13) and built three iterations, each
  failing tests → code: the three emails in the recipient's language; the "Email
  notifications" checkbox with a link in every email; Brevo through `django-anymail` in
  production, only to confirmed addresses (`email_verified_at`).
- Showed with a shell experiment that Django already writes the date in Polish
  ("15 marca 2027"), so the language test works before our translations exist.
- Mutation-checked every new test (about 30 mutations, all caught). Sent one real email
  through Brevo inside a rolled-back transaction, so nothing stayed in the database.
- Posted the iterations and six "Docs sync — M4" comments, opened the draft PR, wrote the
  cheat-sheet tab.

**AI failed:**
- The first plan sent emails to every address. That is the reputation problem I raised
  (bounces from made-up addresses, mail to someone else's address); it became D13.
- The spec spoke of a "job title" that does not exist; found while reading the code before
  the tests.
- On the first screenshots the checkbox sat in the middle of the form. Moved to the end, it
  looked like one more trade, so AI added a line. I found the line was almost invisible
  in both themes; now `border-base-content/30`.
- Three older test fixtures that load the production settings did not set the new Brevo
  variables. Locally `.env` hid it; CI failed with 19 errors. Fixed with one shared
  `PRODUCTION_ENV`.
- A subject with a line break made Django refuse the email, and our `except` swallowed it
  silently. Found by a mutation, now covered by a test.

**My part:**
- My criterion for the provider decisions: the emails must really arrive in production.
  So I chose Brevo's HTTP API through `django-anymail` over our own backend or SMTP on
  port 2525.
- My idea: "BauHelfer" in the sender's name and address.
- I asked whether emails were too much for the project. I kept the minimum (three emails,
  plain text) and added my own idea: users can turn them off, because it should be
  flexible and nobody likes spam. I chose one checkbox in the profile form (the same form
  as at signup) plus a link in every email, not a one-click unsubscribe.
- I chose the view, not the model or a signal, as the place that sends.
- I asked why the recipient's language is done now if the translations come in M5; the
  answer went into D8.
- After reading the emails: a greeting with the recipient's name. After the screenshots:
  the checkbox last, under a darker line.
- I raised the risk of emails to unconfirmed addresses for the sender's reputation and
  chose to send only to confirmed ones. I asked how #81's switch fits in. I wanted all
  existing accounts excluded; AI explained an empty `email_verified_at` does that without
  switching off their checkbox.
- My idea: demo accounts for the defense (posted to #96); AI added Gmail "+" addresses.
- I did not let AI change the spec just to record the manual check: it belongs in the PR
  and in #96.
- By hand: created the project mailbox and the Brevo account, confirmed the sender, made
  the keys (the production one with "Transactional email" only), set both variables on
  Render. On my local server I went through the possible scenarios (apply, accept, reject,
  emails turned off) and read the emails in the terminal, and I checked the real email in
  the inbox: sender, Reply-To, text.

**Learned:**
- Why the code that sends needs `translation.override`: Django renders in the language of
  the request, which is the clicker's, not the recipient's.
- Why a green local run can fail in CI: my `.env` had variables that CI does not have.
- Why "may we send there" and "do they want it" are two different fields.

## 2026-11-05 · #81 Email verification at signup

**Task given to AI:** make a new account inactive until its owner confirms the address with
a link from an email, with a demo switch in Django admin. Context: the issue (written after
my decision of 2026-10-08 for an admin switch), and #27's comment and D13: emails go only to
confirmed addresses, and the `User.email_verified_at` field already exists.

**AI helped:**
- Asked 4 defense questions at the start; there were no screens in `docs/mockups/` to compare.
- Explained why Django tells an inactive user "wrong password" (`ModelBackend`), how the
  password reset token works without being stored, and what happens with a made-up address
  (one hard bounce; Brevo then blocks the address, checked in Brevo's docs).
- Wrote the spec `docs/specs/email-verification.md` and built it in three iterations, each
  failing tests → code:
  - the link: an inactive account, an email, a "Confirm email" button, login, a hint at
    login;
  - "Send the link again", at most once every 10 minutes (migration 0008);
  - the `SiteSettings` switch, superusers only (migration 0009).
- Adapted the old tests: removed two that expected login right after signup; the E2E
  `sign_up` helper now takes the link from the email.
- Mutation-checked every new test (about 40 mutations), took screenshots at 360 px in both
  themes, gave steps to check each iteration locally, posted five "Docs sync — M4" comments,
  opened the draft PR.
- At my request, looked back at the session for what to do better next time and set up
  local-only helpers for mutation checks and screenshots.

**AI failed:**
- The first answer gave three decisions in three lines. I asked for more detail; then all
  three came at once, and I asked to take one at a time.
- The "made-up link" test used user id 1, which almost never exists in the test database,
  so the token check was never reached. Found by the mutation check; fixed.
- The spec said the token's own salt is what keeps a reset link from confirming an address.
  The mutation check showed no test fails without it: the signed data already differ. The
  spec now says it is a second guard with no possible test.
- A script that removed an outdated test also removed the next test's decorator. Found in
  the diff before the commit.
- Forgot the issue's "Iterations" block until the end of the ticket.

**My part:**
- For the demo I first wanted "continue without confirming". When AI showed that Gmail "+"
  addresses plus the admin switch cover the demo, I chose required confirmation: "if the
  demo works without it, better make it required". The "+" addresses were my idea.
- On 2026-10-08 I rejected AI's recommendation of an env variable for the switch and chose
  a switch in Django admin, to change it live during the demo, with a history of who
  changed it.
- My criterion for the email decisions: emails must keep arriving, and emails to made-up
  addresses hurt. I asked what happens when someone signs up with an address that does not
  exist. With that criterion I kept "this email is already taken" at signup instead of
  "check your email" for every address: hiding it would mean emailing the owner on every
  attempt.
- I asked why the resend page needs a limit at all. After the example (someone sends 200
  emails to a real person, who marks them as spam), I chose a 10-minute pause.
- For the login hint I chose our own check in the form over `AllowAllUsersModelBackend`, so
  that a user blocked by an admin loses their session at once.
- Production has only test users: no migration for old accounts; I delete them by hand in
  admin after the merge.
- I accepted AI's defaults (the token, a button instead of the link alone, the address on
  the "check your email" page, the email in the page's language, a failed send keeps the
  account, resend for active accounts too, no cache, superusers only): they matched what I
  wanted.
- I said no (for now) to one "yes" for all the commits of an iteration.
- I asked AI to analyse the session for efficiency. I took: one decision at a time, a
  checklist at ticket start, CI in the background, local-check steps after each iteration,
  helpers only on my computer.
- By hand: checked every iteration on my local server (emails in the terminal; the admin
  switch after resetting my local admin password) and looked at the screenshots.

**Learned:**
- How a token can work only once without being stored: it signs data that change after the
  click.
- Why opening a link (GET) must not change data: mail scanners open links too.
- Why the order of URL patterns matters: `verify/resend/done/` would match
  `verify/<uidb64>/<token>/`.

## 2026-11-05 · #28 E2E tests (Playwright) and coverage review for M4

**Task given to AI:** "task 28": E2E tests of the M4 flows (apply → accept → contacts,
reject, job filled) and a coverage review for applications. Context: the #21 ticket as the
model, the spec items that wait for this ticket (accept-reject.md D16: the confirm dialog;
my-jobs.md AC8: the status tabs).

**AI helped:**
- Found what only a browser can check: the CSRF tokens, the `confirm()` questions before
  Reject, Cancel and Withdraw, and the script of the status tabs; and the 6 uncovered lines.
- Wrote 7 E2E tests in `tests/e2e/test_application_flows.py`, all on 360 px phones: the
  worker and the employer on two browser contexts at once, emails read from the test
  mailbox and their links opened; the dialogs answered with "Cancel" and "OK"; a name with
  an apostrophe for `|escapejs`; the tabs with a tap and a real finger swipe.
- Explained the cause of the bug I found (below) with numbers from the browser, tried one
  fix as an experiment, then showed three options with their costs.
- Made E2E run Chromium with its scrollbars shown, so CI catches the bug; wrote 3 tests for
  the coverage gaps (now 100 % of lines and branches without E2E).
- Mutation-checked every new test (27 mutants, all caught in the end), posted four "Docs
  sync — M4" comments, opened the draft PR, wrote the defense notes.

**AI failed:**
- Its tab tests passed in headless Chromium, which hides scrollbars, and AI reported "no
  bug". I ran them with `--headed` and one failed: a real bug.
- `Input.synthesizeScrollGesture` did not move the strip; replaced by touch events.
- Two wrong locators (the "Contact" box, the header menu), found by the first runs.
- Put `@override` on a pytest fixture, which is not a method override; removed before the
  commit.
- Once forgot `PYTHONDONTWRITEBYTECODE`: a stale `.pyc` gave a false "9 failed".
- Committed five times without checking the branch: right after `gh issue develop` the
  working copy had gone back to `main`, so all commits landed on local `main`. Found before
  the push and moved to the branch; nothing reached GitHub's `main`.

**My part:**
- I asked why a test ticket needs an "Iterations" block. After the answer (size, not
  features; as in #21) I chose to keep it: the ticket has four independent parts, better
  split them.
- I ran the tab tests with `--headed --slowmo 500` myself and found the bug: with a
  classic scrollbar a tap on a shorter tab left a 15 px slice of the other group.
- I checked production on my phone: no slice there, which matched the cause.
- Of the three fixes I chose `scrollbar-gutter: stable` (A): the simplest code, and it fixes
  a whole class of such jumps, not one case.
- I asked why "another test" was needed; it was a launch setting, not a new test.
- I rejected a separate `bug` issue: "fix it all here in a separate commit". The bug was
  found and fixed in the ticket that found it; a separate issue would only repeat what the
  PR already shows: the failing commit cdb11c0 and the fix 30213ca.
- I accepted the other defaults (two browser contexts, the swipe, the coverage tests with
  `monkeypatch`): they matched what I wanted.
- By hand: ran every iteration locally ("all green", "100 of 100") and looked at the
  screenshots.

**Learned:**
- Why a headless browser can hide a bug a laptop shows: it hides scrollbars, so the page
  never changes its width.
- How one test drives two logged-in users at once: a browser context per user, each with
  its own cookies.
- Why 100 % coverage is not "everything is checked": a line can run without its result being
  checked; the mutation check shows which lines a test really guards.

## 2026-11-06 · #96 Docs sync — M4

**Task given to AI:** run `/sprint-docs` for M4: handle the 62 comments collected in #96 and
check `docs/PLAN.md`, `CLAUDE.md`, `docs/SECURITY.md`, `docs/TESTING.md`,
`docs/mockups/README.md`, the specs and `README.md` against the board and the code.

**AI helped:** drafted a table "comment → proposal → why" and the changes per doc, then made
10 doc commits after my answers. SECURITY.md got three new sections (Applications and
contacts, Email and address confirmation, Logs); a script checked that every linked file and
every test name in it exists. Checking against the board found what no comment said: #143 was
not on the board and had no Kind or `stretch` label, #121 and #133 had moved to M8, and PLAN
counted 91 issues instead of 94. Three SECURITY rows had become false during the sprint ("Apply
posts to a stub", "Emails go to the console", "decided in #24"). It rewrote 35 places in 10
older specs in the first person and noticed two where "my" meant Claude. It posted 6 comments
into later tickets (#35, #37, #46, #48, #73, #84) and one reply per #96 comment.

**AI failed:**
- It counted 56 comments in the draft; there were 62, found when matching replies to comments.
- In the SECURITY draft it wrote `templates/jobs/email/` for the email templates; the link
  check script caught it before the commit (`templates/emails/`).
- In the mockups rows it first copied decision numbers from a #24 comment; one (D9) pointed to
  the wrong decision, found by checking the spec itself.
- The first-person rewrite missed phrases split over two lines and the "(student, date)"
  headings; a grep for "student" afterwards found them.

**My part:**
- AI proposed to reject five polish ideas (sticky tabs, button colours, status badge on cards,
  message out of view, favicon) as "features first". I asked: "if we just ignore them, why were
  they written?" They went to #48 and #84 as candidates instead, with no new tickets.
- I asked whether specs should be edited at all. Of three options (frozen like mockups,
  pointers only, rewrite) I chose pointers only: a decision is never rewritten, a later ticket
  adds "Replaced by / Changed by #N". Now a rule in `CLAUDE.md`.
- Specs in the first person was my idea from #23; I chose to rewrite the older ones too, not
  only add the rule, so that all specs read the same at the defense.
- From #23: I had rejected a test for links between docs ("too many tests already") and chose
  a checklist item in `/sprint-docs` instead; added here with the README links.
- I accepted leaving "filled job cannot be cancelled" and "work permit cleared by an admin" as
  known limitations, and asked for the first one to go to #37 as a comment.
- I approved every GitHub post in two steps: the 6 comments in full, then the replies as one
  table.

**Learned:**
- Why a decision record gets a pointer instead of an edit, like an ADR: the old text proves
  what was decided before the tests, the pointer shows it is no longer current.
- Why docs are checked against the board and the code, not only against the notes: the
  missing #143, the moved #121 / #133 and three stale SECURITY rows were in no comment.

## 2026-11-06 · #29 Django i18n setup + language switcher (DE, EN, RU, UK, PL, RO, TR)

**Task given to AI:** set up Django i18n for the 7 languages, add a language switcher to the
header and store a logged-in user's choice in `preferred_language`, following the ticket
workflow: spec, failing tests, code, then the CI check for untranslated strings.

**AI helped:** found before the spec that the issue's CI check would turn this PR red, because
the ~390 M2–M4 strings are translated only in #30, and that `gettext` was not installed. It
also noticed that `preferred_language` could be set only in the admin. It wrote
`docs/specs/i18n.md` (D1–D14), 21 + 18 tests, the settings, `UserLanguageMiddleware`, the
`LanguageView` around Django's `set_language`, the switcher template and the `.po` / `.mo`
files for 6 languages. It also wrote the check in `tests/translations.py` (`msgfmt
--statistics`, `.mo` compared by content), the CI step and the `CLAUDE.md` commands. It
explained the request path through the two middlewares and what `.po` and `.mo` are.

**AI failed:**
- The switcher showed "Английский" instead of "English" on a Russian page:
  `{% get_available_languages %}` translates the names. Found in a page dump of a failing old
  test; fixed with `name_local|capfirst`, plus a test.
- The logged-in header was 10–29 px wider than a 360 px screen. 8 E2E tests caught it.
- In the first defense question it took for granted that `.mo` files stay out of git, without
  checking whether Render can compile them. My question changed that (D4).
- The first `xfail` marker also swallowed a `ModuleNotFoundError`; seen on the first run,
  fixed with `raises=AssertionError`.
- No test covered a broken `.po`: the `check=True` mutant survived until a test was added.
- `makemessages` marked every new `.po` header `#, fuzzy`; found before the first compile.
- The spec first planned `msgattrib`; a quick try showed `msgfmt --statistics` is simpler.

**My part:**
- Before choosing cookie vs URL prefix I asked what the cost of the cheaper option is. After
  the list (one language for search engines, one URL with different HTML, a costly change
  later) I kept the cookie: less code, and a shared link opens in each reader's own language.
- I asked where `preferred_language` is chosen on the site: nowhere, only in the admin. So the
  switcher became the place where it is set.
- I asked whether `gettext` should be needed only locally. That question turned into D4: the
  `.mo` files go into git, so Render needs no `gettext`.
- I asked whether `gettext` goes into the project dependencies: no, it is a system program;
  it went into `CLAUDE.md` and the CI workflow instead.
- For the xfail test until #30 and the profile winning over the cookie, the recommendations
  matched what I wanted.
- I answered the four defense questions myself before the cheat sheet; two answers had the
  language in the session instead of the cookie.
- I ran the site locally and went through the check steps (switching as a guest, switching
  when logged in, logging in again), and looked at what is in the translation files now.

**Learned:**
- How a page gets its language: LocaleMiddleware reads the cookie, then the browser's
  Accept-Language, then LANGUAGE_CODE; our middleware runs after authentication, because it
  needs request.user to switch to the profile language.
- What a strict xfail is for: a known failure that turns CI red once it is fixed, so the
  marker cannot be forgotten; `raises` keeps unrelated errors visible.

## 2026-11-07 · #30 Translate all existing UI strings from M2–M4

**Task given to AI:** translate the ~336 UI strings of M2–M4 into DE, RU, UK, PL, RO, TR,
remove the `xfail` marker left by #29, fix the untranslated "€/h" and check the layouts that
longer translations might break (notes in the issue), following the ticket workflow.

**AI helped:** wrote `docs/specs/translations.md` (D1–D17, a 12-word glossary in 6
languages) and split the ticket into four iterations. It drafted RU / UK itself and ran four
translator agents for DE / PL / RO / TR, then four back-translation agents that saw only the
translations, and compared the 1344 pairs. It added `--check-format` and `--check-header` to
the translation check, a CI step that fails when `makemessages` would change `locale/`, and
tests for the rate, placeholders, plural forms and the page language. It wrote a temporary
Playwright probe that opened 20 pages × 7 languages at 360 px and listed every element sticking
out, and fixed what it found (header paddings, hyphenation, badges, profile cards).

**AI failed:**
- It filled only 2 of the 4 Russian / Ukrainian plural forms (`makemessages` writes 2), so
  5–20 showed English ("16 open"). No test caught it; seen on a screenshot. Fixed with
  `msgfmt --check-header` and a test (D14).
- The RU / UK review table it gave me missed the first string ("Profile"): an off-by-one in
  its script, found while preparing the back-translation.
- The spec first said a broken placeholder always gives error 500; a template falls back to
  English instead. Corrected before the commit.
- `hyphens-auto` alone did not help Polish (Chromium has no Polish dictionary); the probe
  showed it, `break-words` was added.
- The first screenshots were covered by the Debug Toolbar; the probe also reported the
  swipe carousel's hidden tabs as overflow, checked on screenshots and ignored.

**My part:**
- I chose back-translation for DE / PL / RO / TR (D1), screenshots before fixing long words
  (D2), moving my E2E idea from #16 to #40 (D3), a CI step for `makemessages` (D4) and the
  polite address everywhere (D5). The recommendations matched my criteria: simple code and
  usability first, new ideas go to an existing ticket.
- I reviewed all RU / UK strings side by side and changed nothing; I accepted the glossary
  ("вакансия", "заявка") and all four back-translation fixes.
- I noticed myself that some words ran out of their boxes in Russian.
- On the RU profile I saw half the screen empty and asked to fix it; I chose labels above
  values on phones (D17).
- My idea to build the profile like the mockup, so it looks the way an employer sees it, I
  moved to #39, where the rating will be added to the same header.
- I checked everything on the local server, in DevTools on my laptop at phone width: the
  rate, the language switch and the pages in each language.

**Learned:**
- Why a missing plural form shows English without any error: gettext picks the form by a
  formula in the `.po` header, and an empty form falls back to the English msgid, so only a
  check like `msgfmt --check-header` can see it.
- What back-translation can and cannot prove: it catches a wrong meaning (a "work permit"
  instead of "the right to work"), not clumsy style; a native speaker is still the real check.

## 2026-11-10 · #31 Claude API translation service with DB cache

**Task given to AI:** build the service that translates user texts (jobs, messages) with the
Claude API and keeps the result in the database, following the ticket workflow. Before the
ticket I asked what the API would cost, whether there are alternatives, and whether my
school's Claude subscription could be used.

**AI helped:** estimated the cost per translation and compared Claude, DeepL API Free / Pro,
Gemini free and a "translate in Google" button. Before the spec it checked the official
pages: Anthropic's API data is not used for training, is deleted within 30 days and comes
with a DPA; DeepL's free API terms allow storing texts forever and forbid personal data. It
wrote `docs/specs/ai-translation.md` (D1–D14), a `translations` app with `translate()` /
`forget()`, a cache keyed by SHA-256 + language, a translator chosen by the setting
`TRANSLATION_BACKEND` (like `EMAIL_BACKEND`), a fake translator for local runs and tests and
`ClaudeBackend` on `claude-haiku-5-5` with a prompt that treats the user's text as data. It
checked the Haiku 5.5 docs before the code (no `temperature`, blocks read by type). Tests use
a recording translator and a fake `anthropic` client, so CI needs no key. It walked me
through the Console setup step by step and explained what identity federation is and why
it does not fit Render.

**AI failed:**
- Its first cost estimate was $0.00025 per translation; the manual check measured about
  $0.00005, five times less.
- In the first comparison it listed DeepL Free as "company in Germany" from memory; only
  the check of the official terms showed that the free API may store texts forever and
  forbids personal data.
- Two tests were too weak, found by mutation checks: no test noticed returning the
  translator's answer instead of the saved row when two requests race (a new test), and the
  prompt-injection test checked single words that stayed in other sentences (now it checks
  the whole rule).
- It wrote D14 into the spec as "accepted" before I had said yes; it asked before the
  commit.

**My part:**
- I set my criteria: a one-time $5 is fine, GDPR matters, AI in the project is a plus.
- I asked to support both translators with a choice, then decided to do DeepL now and add
  AI later. After the DeepL terms (texts stored forever, no personal data allowed) I went
  back to Claude.
- I chose `forget()` to delete a text's translations when its job or message goes (D3,
  option C), against keeping them forever or deleting them by age.
- I accepted Claude's defaults D4–D14 (model, fake translator, hash only, no admin, a cut
  answer raises): they mostly matched my criteria, and what was unclear we discussed first.
- I created the Console account on the project's Gmail, not the school address, with $5
  prepaid, no auto-reload and a $5 monthly limit; ran the manual check with a separate key
  (German and Polish: phone number and count kept, terms right) and deleted that key; added
  the production key on Render.
- The model transliterated the name ("Iwan", Polish "Iwana") instead of keeping Cyrillic; I
  kept it: from my own experience, people who do not know Cyrillic cannot read it and find
  it hard to read.

**Learned:**
- How a setting like `TRANSLATION_BACKEND` lets tests replace a paid API: the code asks the
  setting for a class, so tests plug in a fake one and never call the network.
- Why a cache must never store a cut-off answer: it keeps whatever it gets forever, so the
  translator raises instead and the next reader asks again.

## 2026-11-10 · #34 Error handling and cost limits for the AI service + tests with mocked API

**Task given to AI:** make the translation service from #31 safe: show the original text
instead of an error, limit text length and requests, test it all without the real API.
Following the ticket workflow, one decision at a time.

**AI helped:** found the facts before the forks: `Job.description` had no length limit, the
job page is public (readers can be anonymous), and the `anthropic` client waits up to 10
minutes and retries twice by default. It worked out the cost from the token counts of the
#31 manual check (about 2 characters per token) and showed that prepaid credits already cap
the money, so a limit protects the service, not the wallet. It wrote the #34 section of
`docs/specs/ai-translation.md` (D15–D22), `Translated(text, ok)`, a shared
`TranslationError` that the Claude translator raises for every `anthropic.APIError`, the
length and daily limits counted from the cache table, timeout 10 s / 1 retry /
`max_tokens` 1500, and the 1000-character job description with its help text in 6
languages. Tests build the API errors as objects and use fake translators; 24 mutations
were all caught. It seeded my local database with 6 jobs in 6 languages with photos for
the manual check, and explained how to set the spend limit in the Console.

**AI failed:**
- Its helper script for mutation checks left a stale `.pyc`: a same-size mutation
  (`300` → `500`) undone within the same second kept failing tests after the undo. Found
  when the full test run failed; fixed with `touch` after the undo.
- One mutation hit a comment instead of the code and reported "no test fails"; repeated on
  the code line.
- An integration test used `"Abriss " * 143` as 1001 characters; the form strips the last
  space, so 1000 were left and the job was saved. Found when the test passed against the
  code it should fail on.
- `makemessages` re-wrapped every `.po` file (+780 lines); it edited only the changed entry
  instead.
- It first called "Dzwonićdo" and "minibędzie" mistakes of the model and said a
  same-language translation spoils the text. My second run from the cache showed the
  spaces are there: the words were glued when I copied the output from the terminal. Only
  "рigips" (Cyrillic "р") was a real mistake.

**My part:**
- I chose `Translated(text, ok)` over returning the original silently or raising (D15).
- My idea: limit the job description instead of only limiting requests. I asked for
  examples of 1000 and 2000 characters and chose 1000 (D16): 2000 is too much for one job.
- I chose one daily limit for the whole site, 300 a day, over a per-reader limit (D17):
  even under abuse the $5 last until the defense.
- I accepted Claude's defaults D18–D22 (timeout, `max_tokens`, error class only in the log,
  `TextField` so the migration cannot fail): they matched what I wanted.
- I asked for fresh local jobs with photos to check the translation, ran the real
  translation of 6 jobs into Russian and Polish with a separate key (12 calls, about
  $0.0016), checked the cache in the database and with a second run, which caught the
  terminal-copy mistake, and deleted the key.
- In the Console I lowered the monthly limit from $5 to $3, so that credit is left for next
  month and the defense, and checked that auto-reload is off.

**Learned:**
- Why a failed translation must not be cached: the cache keeps what it gets forever, so a
  temporary API error would hide the translation for good.
- Why a limit counted from saved rows survives Render's sleep while a counter in memory
  would not, and why a limit on new texts protects more than a limit per reader.

## 2026-11-10 · #32 Auto-translate job descriptions, "show original" toggle

**Task given to AI:** show job descriptions in the reader's language with the translation
service of #31 and #34, label them as translated by AI, and add a "Show original" toggle
with HTMX. Following the ticket workflow, one decision at a time, in two iterations.

**AI helped:** compared the job page with the mockup, wrote `docs/specs/job-translation.md`
(R1–R13, D1–D14) and split the work into two iterations. It added language detection on
save (`detect_language()` in the service and in `ClaudeBackend`: a one-code prompt,
`max_tokens` 10, an unexpected answer is an error, "other" becomes an empty language),
`description_for()` that decides between own text, same language, original, translation
and "not available", 8 whole-sentence labels in 6 languages, forgetting old translations
on edit and through a `post_delete` signal, and the toggle as a link to the same page with
`?original=1` that HTMX turns into a swap of one card. 42 mutations, all caught. It
clicked the toggle once in a real browser with a throwaway script, prepared the temporary
settings for my manual check with the real API and removed the fake rows from the dev cache
first. It explained what a Django "backend" is, with our three examples (email, storage,
translation).

**AI failed:**
- Its first fallback for a language not among our 7 was to keep the employer's site
  language: a German reader would have got an Arabic job untranslated. My question found it.
- An integration test meant a guest to open the job, but `employer_client` and `client` are
  the same object, so the "guest" was the owner and nothing was translated. Found when the
  test failed; fixed with a separate `Client()`.
- The prompt test checked only the word "other": a mutation removing the rule "or other for
  any other language" was not caught. The test now checks the exact phrases.
- The spec of iteration 2 contradicted itself (R12: no translator call with `?original=1`;
  AC11: show a failed translation there). It noticed this before writing the tests and fixed
  the spec.
- `makemessages` re-wrapped the `.po` files again (+780 lines); it kept only the new entries.
- In iteration 1 it put the new view code between a comment and the code the comment
  explained; it noticed and fixed it in iteration 2.

**My part:**
- I chose to translate for guests too (D1): there are no users yet, the cache and the
  daily limit of #34 are enough.
- I chose language detection by Claude on save (D2).
- My question "what happens if someone writes in a language that is not ours?" found the
  Arabic bug; I chose an empty language with the label "Translated by AI" (D3).
- I asked for a "Translating…" note while the first reader waits, and dropped it when it
  needed a second HTMX request: the first reader can wait 2 seconds (D4).
- I asked what "original" means: the whole page or only the text. I chose only the
  description because most jobs will be in German and the worker needs the employer's own
  words (D5).
- I rejected a separate URL for the card as too much and chose the same page with
  `?original=1` (D6).
- I accepted Claude's defaults D7–D13: they were small, with little to argue about.
- On job 106 I noticed that the languages did not match: the dev cache mixed real
  translations from #34 with "[uk] …" from the fake translator.
- I found the name `FakeBackend` unclear and asked why it is a "backend". I named it
  "fake Claude" myself, and it became `FakeClaudeBackend` (D14).
- I moved the manual check to after iteration 2 and ran it myself with a separate key:
  3 jobs in Ukrainian, the toggle without new calls, and a new Russian job detected as `ru`.
  Then I deleted the key.

**Learned:**
- How HTMX `hx-select` swaps one part of a normal page without a second view.
- What a Django backend is and how a setting chooses it.

## 2026-11-12 · #33 Auto-translate application messages

**Task given to AI:** show application messages to the employer in their own language with
the translation service of #31 / #34, with the label and "Show original" toggle of #32, one
toggle per message. Following the ticket workflow, one decision at a time.

**AI helped:** found that the only place an employer reads a message is the job page (emails
carry no message text), compared it with the "My jobs" mockup and wrote
`docs/specs/application-translation.md` (R1–R17, D1–D12) in three iterations. It moved the
rule "who sees the original, who a translation" into `shown_text()`, which takes plain
values, and the label with its toggle into one template, with the #32 tests still green. It
added `Application.original_language` found when the message is sent, the translation into
the employer's language at sending time, `translate_many()` (all cached messages in one
query), `messages_for()`, a `post_delete` receiver that forgets a deleted message's
translations, and `?original=<id>` that swaps only one message's block with HTMX. 31
mutations, all caught after the fixes below. It took 360 px shots in both themes and clicked
the toggle once in Playwright with a throwaway script (not committed). It explained the
four layers with a diagram, what `ShownText` is and why it is frozen, and when a rule
belongs in a model property and when in a function.

**AI failed:**
- Its first place for the rule was `translations/display.py`, inside the translator. My
  question showed the translator would then decide for the pages.
- Its own new unit test was flaky: `ShownText.label` is lazy and was translated into the
  Polish an earlier test left active. It passed in the random order of the full run and was
  found only by the mutation check in a fixed order. Fixed with `translation.override("en")`.
- Its sending tests followed the redirect to the worker's page in Ukrainian, which
  translated the job description: an extra call and a Ukrainian "Application sent.". Found
  when they failed; fixed by not following the redirect.
- A lambda in a loop read the loop variable when called (ruff B023); fixed with a default
  argument.
- A cache lookup without the language filter was not caught by any test: an employer could
  have got a Polish translation. Found by a surviving mutation; a test was added.
- It wrote 5 lines in `translate_many()` that only repeated what `translate()` and Django
  already do. Found by surviving mutations; removed instead of tested.
- A #23 test failed after the new field: an application without a language is now
  translated (D10). Correct behaviour; the test got `original_language="en"`.
- Moving the label strings made `makemessages` re-wrap every `.po` file; it changed only the
  `#:` lines and put the entries where `makemessages` would, so CI saw no change.

**My part:**
- I chose to translate a message when it is sent, into the employer's language: "the worker
  waits 2 s rather than the employer 16" (D1).
- I chose one query for all messages: "of course one query", to keep the rule of #23 (D2).
- I asked whether deciding what to show is the translator's job. It is not: the rule stays
  in `jobs`, without models, and #36 reuses it with its own wrapper (D5). I also asked how
  #36 will reuse it.
- I asked to do the refactoring as its own first iteration (D11).
- I asked why rename `Description` if nothing changes; after the answer (the change that
  matters is the function without a model, the name is for the reader) I chose to rename
  it (D12).
- I accepted Claude's defaults D3, D4, D6–D10: they were small and repeated decisions of #32.
- I checked every iteration by hand on `runserver`: the translated message, the label, the
  toggle without a reload, `?original=abc`, and that deleting the worker removes the
  translations.

**Learned:**
- What N+1 is and how one `__in` query avoids it.
- Why a lazy translated string makes a test depend on the order of tests.

## 2026-11-12 · #37 Mark job as done

**Task given to AI:** start sprint M6 (due 15 Nov) and do #37: the employer marks a job done
after the work, which unlocks the reviews of #38. The issue also had two questions left from
#96: whether a filled job can be cancelled (and whether its workers are told), and whether
the edit and cancel views should refuse a job that is over.

**AI helped:** it laid out the sprint's dependencies and the options for making it smaller.
It compared the issue with the "My jobs" mockup and found every "revisit in #37" in the
specs, `SECURITY.md` and the issue comments before writing the spec. It wrote
`docs/specs/job-done.md` (D1–D13, two iterations), the failing tests, then `Job.can_mark_done`,
`Job.mark_done()` (row lock, read again), `JobDoneView`, the "Done" tabs, the 404 for jobs
that are over, `Job.cancel()` for filled jobs returning the cancelled applications,
`notify_cancelled()` with one email template for both cases, and translations into 6
languages. Back-translation of DE/PL/RO/TR was done by separate agents. 25 mutations, all
caught after the fix below. 360 px shots in both themes, and the cheat-sheet tab.

**AI failed:**
- The test for the worker's "Done" tab did not check its position: with no pending
  application, "Done" after "Pending" also passed. Found by a surviving mutation; a pending
  application was added to the test.
- The first failing-tests file of iteration 2 imported `notify_cancelled` by name, so the
  whole run stopped at collection. Changed to `notifications.notify_cancelled`, so each test
  fails on its own.
- The English email said "start at 8 a.m.." (two dots): the time format already ends with a
  dot. Found when it printed a real email; the dot went from the English sentence only.
- In `ApplicationCancelView` it sent the email before the log lines, unlike
  `JobCancelView`. Found in the `runserver` log I pasted; moved after them.
- The rule "a ticket that changes a mockup screen updates `docs/mockups/built/`" did not fit:
  the script shoots the first tab ("Open"), where nothing changed. The PNGs were not updated;
  noted in Docs sync M6.

**My part:**
- Sprint: Claude recommended cutting M6 to 5 tickets (auto-translation to Stretch). I chose
  the whole sprint, a couple of tickets a day: there is still time to do everything I
  planned.
- D1: "Mark as done" only after the work ends, not from the work date as the issue said. I
  think it is more correct: someone may drop out during the work.
- D2: I asked "what if it was cancelled?" before deciding; then chose that an open job with
  at least one accepted worker can be marked done too, not only a filled one.
- D10: Claude recommended leaving "a filled job cannot be cancelled" as it is. I chose that
  it can be cancelled and every worker gets an email, "otherwise the rating gets lost":
  a worker who is not told may come for nothing, and a late cancel costs the employer
  nothing.
- D11: a fixed email text; the employer's reason I kept as an improvement. My ideas went to
  other tickets: a cancellation message (with the reason) in the chat → #35; rating a late
  cancellation → #38.
- I accepted Claude's defaults D3–D9, D12, D13: they were small, and they matched what I
  wanted.
- I checked both iterations by hand on `runserver`. When no emails appeared, it turned out
  my test workers had no confirmed address (the rule of #27), not a bug; after confirming
  them I saw the cancel email in Russian and English, and "your place" in Ukrainian.

**Learned:**
- Why the model checks the rule again under a row lock although the template already hides
  the button.
- Why `list()` is needed before `update()` in `Job.cancel()`.

## 2026-11-13 · #38 Reviews and ratings in both directions

**Task given to AI:** do #38: after a job is done, the employer and each accepted worker
rate each other. My open question from #37 was in the issue: should a worker be able to rate
an employer who cancels at the last minute?

**AI helped:** it compared the issue with the "Worker profile" and "My applications"
mockups and put the forks to me one at a time, each with an example and a cost table. It
wrote `docs/specs/reviews.md` (D1–D17, three iterations) and the failing tests. Then it wrote
the new `reviews` app: `Review` with two database rules (one review per side, rating 1–5),
`Job.done_at`, `Application.can_review()` as the one place that decides who may review, and
`Review.is_visible`, which is computed when read, with no scheduled job. On top of that: the
review page, the "Rate" / "Rated ★4" buttons with no query per card, the email to the
workers when a job is done, "Rate the workers" on "My jobs", the worker's landing page after
login, and the link back from the job page. It translated everything into 6 languages; DE,
PL, RO and TR were back-translated by separate agents. It ran 47 mutations, took 360 px shots
in both themes, drafted the Docs sync comments and wrote the cheat-sheet tab.

**AI failed:**
- My first question about the tags ("are there stars for each tag?") showed that its
  proposal did not say there is one rating per job. Later its table for the back link
  mentioned the employer, and I thought it was changing the employer's page. Both needed a
  second, clearer explanation.
- Four mutations survived. Twice a check duplicated `can_review` (a filter in the review
  view, a status check in `has_workers_to_rate`), and both were removed. Twice a test was
  missing or weak: the "job not done" test passed because of the deadline, not the status,
  and nothing checked that "Rated ★4" disappears after the deadline. A test was fixed and one
  was added.
- Its own translations had 7 style problems found by back-translation: a vague date in DE,
  "Pana/Pani opinia" in PL, "Notă" and "Evaluat" in RO, a broken phrase in TR. gettext also
  offered wrong "fuzzy" guesses ("Rating" → "Painting"). These were replaced before
  compiling.
- One test used a URL name that does not exist (`job_list`). Twice ruff refused a mutable
  class attribute. Both were caught by the test run and the linter.
- It sent two GitHub writes in one command, and auto mode blocked it. It worked one command
  at a time.

**My part:**
- D1: I liked option B more (a worker can rate an employer who cancels less than 24 hours
  before the start). I chose A, only done jobs, because time is short. B is kept as an idea
  in Docs sync M6, and the limitation is written down.
- D2: Claude recommended a public comment, as on the mockup. I chose stars plus positive
  tags instead: a review takes little time, and no AI translation or moderation is needed. I
  wasn't sure how to count the tags, so that went to #39.
- D3 (hidden until both sides rate, or for 14 days), D4 (one review page) and D5 (email to
  the workers): I took Claude's recommendations because they matched what I wanted.
- D6–D14: I accepted Claude's defaults: they were small, and they matched what I wanted.
- My own ideas after trying it locally: tags one per row ("I don't like that the text
  wraps"); "Rate the workers" on "My jobs" (D15), because the worker saw the button in the
  list and the employer did not; a worker lands on "My applications" after login (D16), "so
  they get used to clicking there right away"; "← My applications" on the job page for a
  worker who applied (D17).
- I checked every iteration by hand on `runserver`, including the "Rate the employer" email
  in the console. I read the RU and UK translations and accepted the back-translation fixes.

**Learned:**
- Why a unique constraint in the database is needed although the form already checks: two
  tabs can both pass the form.
- Why a template cannot call `can_review(user)`, and how `prefetch_related("reviews")`
  keeps the buttons to one query for the whole page.

## 2026-11-16 · #39 Show rating on profiles and applications

**Task given to AI:** show the reviews of #38 on profiles and in the applications list
(issue #39), with two inputs of mine from earlier tickets: build the worker profile like the
mockup (#30 comment) and decide how to count the tags (open question from #38).

**AI helped:** it wrote the spec `docs/specs/ratings.md` and brought the forks one at a time,
each with an example. It moved the visibility rule of `Review.is_visible` into one database
query (`visible()`, with `Exists`), so the applications list gets every worker's rating in one
grouped query, and a test counts the queries. It wrote the tests first, the code in four
iterations, and the employer's public page. The translations into 6 languages followed; DE,
PL, RO and TR were back-translated by four separate agents. It ran about 60 mutations, took
360 px shots in both themes (and in German), saved the built worker-profile screenshot,
drafted the Docs sync comments and wrote the cheat-sheet tab. When I asked, it cleaned the
local database down to six test accounts and wrote a seed script for local checks.

**AI failed:**
- Its first screenshot run showed error 500 on the worker pages: its own test data used a
  skill code that does not exist (`cleanup`). It found this by looking at the shots.
- One of its tests failed because it changed a profile with `.update()` in the database while
  the user object still held the old profile in memory. The test was fixed, not the code.
- Three mutations survived. The tag test passed without sorting, because the most frequent tag
  also came first in the list. "★ 5" was found in the head ("★ 5.0") instead of the review,
  and the review's tags were found in the summary. All three tests were strengthened.
- The screenshots showed three layout problems: the rating broke "2 workers · ★ 4.7 (3)" at
  360 px, my own page said "Allowed to work in Germany" twice, and the blocks in the job
  page's employer card stuck together.
- Its German screenshot run failed once: it set the language before the login, so the login
  form had German labels.

**My part:**
- D1 "On time · 7 of 9": I took Claude's recommendation because it misleads the least: an
  unticked tag does not read as the opposite.
- D2 only visible reviews count: the recommendation matched what I wanted, and I did not want
  different sets of rules on different pages.
- D3 no worker names over reviews: to protect workers' data, since the employer's card is
  public.
- D4: when D4 was about only a summary on the job page, I asked about the asymmetry: a worker
  has a page for employers, an employer has none. The question came to me during manual
  testing. It led to the employer's public page.
- D12: Claude noticed that the mockup's "Confirmed: allowed to work in Germany" reads as if
  the site had checked documents. I chose "(confirmed by the worker)", and on my own page
  "You confirmed it on <date>." instead of a second line.
- D9 (the worker card like the mockup) was my idea from #30. D5–D8, D10 and D11 were
  Claude's defaults, and I accepted them.
- I asked to keep only six local test accounts and to build test data with them, because
  finding fitting data by hand was hard.
- I checked the RU and UK translations and every page on my local server with those accounts.

**Learned:**
- Why a hidden review must not change the average: otherwise the average gives away what the
  other side rated before I rate back.
- How `values().annotate()` turns into one GROUP BY query, so the applications list asks for
  every worker's rating at once instead of once per worker.

## 2026-11-17 · #35 Chat per accepted application (HTMX polling)

**Task given to AI:** build the chat of an accepted application (issue #35): only the two
participants, new messages without a reload, an unread count in the navigation. Two open
questions from earlier tickets were to be decided here: whether the phone is still needed
(#25) and whether a cancellation should appear in the chat (#37).

**AI helped:** it compared the chat mockup with the app, wrote the spec `docs/specs/chat.md`
and brought five forks one at a time, each with an example and a table of costs. It split the
ticket into three iterations (chat page, polling, unread count + "Chats" page), wrote the
failing tests first each time, then the new `chat` app, the project's first context processor
and the templates. It explained D3 and D9 again with examples when I did not understand them.
It ran about 70 mutations, checked the polling in a real browser (Playwright: `204, 204, 200`,
my draft in the text box kept), took 360 px shots in both themes, measured the 204 against the
page, translated the 17 new strings, had DE / PL / RO / TR back-translated by a separate agent,
saved the built chat screenshot, drafted the Docs sync comments and wrote the cheat-sheet tab.

**AI failed:**
- Its own spec (R17) said that the empty 204 makes fewer database queries than the page. The
  test showed 4 and 4. It measured what the 204 really saves (~9 KB of HTML, about half the
  time) and corrected the spec and the test.
- 15 mutations first survived. One test looked for `Olga's chat`, but Django escapes the
  apostrophe, so the check could never fail. In another test the expected order of chats came
  out by chance from the ids. A back link was hidden by the same link in the navigation. A
  date line used the UTC day instead of Munich's (now a test with 22:00 and 00:30). The
  tests were strengthened. One mutation showed that a status filter in the "Chats" query only
  repeated `chat_readable`, so it was removed from the code.
- Its first commit was stopped by the ruff hook (RUF012 on the form's `Meta`); fixed with the
  project's usual `noqa`.
- It reported an 86 px horizontal overflow on the chat page. It turned out to be Django's 404
  debug page: the seed data had been recreated, so the chat id was different. The real page
  has no overflow.
- The tool it used to fill the `.po` files rewrapped long lines; it put the gettext format
  back with `msgcat`, so the diff shows only the new strings. The back-translation found TR
  "kapandı" ("has closed") where a state, "kapalı", fits better.

**My part:**
- D1: I chose that the chat stays readable after the job, and I added that the history must
  stay visible after a cancellation too.
- D2: I wanted a system line "Cancelled by the employer" in the chat, but left it out for lack
  of time. It is recorded as an idea in #98.
- D11: Claude recommended rendering the whole page on every poll (A); I chose C, the empty 204
  when nothing is new, so as not to load the free Render server for nothing.
- D15 `read_at` on each message and D16 a "Chats" page instead of counts on three pages: I
  accepted Claude's recommendations because its arguments convinced me: the count query reads
  as a sentence, and every chat is two taps away for both sides.
- I asked for D3 and D9 to be explained again before accepting the defaults.
- I checked all three iterations on my local server with two browsers (sending, polling, the
  badge) and reviewed the RU and UK translations.

**Learned:**
- How HTMX polling works with `hx-select` and an empty 204: the open chat asks every 4
  seconds, and only something new replaces the message list.
- What a context processor is and why the unread count needs one: the navigation is in
  `base.html` on every page, so one function gives the count to every template.

## 2026-11-17 · #36 Auto-translation of chat messages

**Task given to AI:** translate the chat of #35 for each reader, reusing what #32 / #33
built: the rule `shown_text()`, `translate_many()`, the label template and `forget()`, as the
Docs sync M5 comment on the issue asked. A spec first, then three iterations in one branch.

**AI helped:** it compared the chat mockup with the app, wrote the spec
(`docs/specs/chat-translation.md`, D1–D12) and explained the one real fork, when to translate,
with an example (Andrii writes Ukrainian, Klaus reads German) and a table of who waits. It
wrote failing tests before each iteration, then `Message.original_language` with its
migration, the forget signal, the wrapper `chat/shown_text.py` (`chat_messages_for`,
`chat_previews_for`), detection and translation in `ChatView.post`, "Show original" per
message and the translated previews on "Chats" with two `Subquery`s in the same query. When I
asked why previews need more code if the message is already translated, it explained that the
translation sits in the cache and every page has to read it, with a diagram. It ran 32
mutations, took 360 px shots of both sides and both themes, updated the built chat screenshot
(Turkish messages read in English), drafted the Docs sync comments and the cheat-sheet tab.

**AI failed:**
- "Show original" in the chat did nothing in a browser, though every test passed. The poll
  kept `{"after": <id>}` in `hx-vals` on the message list, and HTMX adds a parent's `hx-vals`
  to every request inside it, so the click asked `?original=1&after=1` and got the 204 of
  "nothing new". The Django test client runs no JavaScript, so no test could see it. Its first
  fix, `hx-disinherit="*"`, did not work either: it reproduced the click with Playwright, read
  the htmx 2.0.10 source (`hx-vals` is collected from all parents regardless), and moved
  `after` into the poll's address. Three #35 tests now check `?after=` instead of `hx-vals`.
- A #35 test (same queries for 1 and 5 messages) broke: its messages had no language, so the
  page translated each one. The test helper now writes English messages; the cached
  translations are checked by a new test.
- One integration test was weak: Ivan's "own" message was in his own language, so it would
  pass without the author rule. It changed the test before the first commit.
- The first mutation run failed every test for an unrelated reason: my IDE database viewer
  held the test database open.

**My part:**
- D1: I chose to translate when the message is sent, as in #33: the sender waits about 3 s,
  not the reader.
- D11: Claude recommended leaving the last message on "Chats" in the original (b); I chose to
  translate it (a): a message in another language in a list where everything else is in mine
  would be confusing, and it cost little, two subqueries and one cache query, no Claude call.
- I asked for the spec to be committed separately from the failing tests, as it was done in
  the earlier tickets.
- D2–D10 and D12: I accepted Claude's defaults because they repeat decisions I already made
  in #32 / #33.
- I checked every iteration on my local server with two browsers. In iteration 2 I found that
  "Show original" did nothing; I checked again after the fix. I also disconnected my database
  viewer so the mutation checks could run.

**Learned:**
- Why a test client cannot catch an HTMX bug, and why `hx-vals` on an element reaches every
  link inside it: the poll's `after` went with my "Show original" click.
- The difference between "translated" and "shown translated": the translation sits in the
  cache, and every page that shows a text has to read it from there.

## 2026-11-17 · #40 E2E tests (Playwright) and coverage review for M6

**Task given to AI:** write the E2E tests for the M6 flows (chat with translation → job done →
both reviews → rating) and review the test coverage of chat and reviews. The issue also held
two of my comments: the German "fits 360 px" test moved from #30, and the two M5 "Show
original" toggles that were only checked by hand.

**AI helped:** it split the ticket into 4 iterations and wrote 4 E2E tests and 3 unit tests:
two phones in two languages (Ukrainian worker, English employer) where a chat message arrives
by HTMX polling without a reload; the M5 toggles on the job page and in the applications; every
page a guest, a worker and an employer can open (34) in German at 360 px; the `__str__` of
Message, Review and Translation (coverage 99.86 % → 100 % without E2E). It explained how
Playwright waits for a poll without `sleep`, why a JavaScript flag proves "no reload", and why
coverage says which lines ran, not what was checked. It mutation-checked every test (22
mutations), moved the shared E2E helpers to `tests/e2e/helpers.py`, measured E2E-only coverage
(86 %) and mapped every E2E test to the issues it covers.

**AI failed:**
- The first chat test guessed two URLs and a msgid variable name; running it found them.
- Its test data marked an application "accepted" in the database without `workers_accepted`,
  so "Mark as done" never appeared. It now accepts through `Application.accept()`, as the
  real code does.
- The "Show original" test did not notice when the whole message list was swapped instead of
  one bubble (a mutation survived): with one message open both look the same. It added a step
  with two messages, and did the same in the M5 tests.
- Some mutations proved nothing: one changed no code, one hit `Review.is_visible`, which only
  tests call, and a `whitespace-nowrap` class had no effect on a daisyUI badge. It replaced
  them with real ones (`ReviewQuerySet.visible()`, an inline style).
- It miscounted 30 characters in the expected `Message.__str__` and fixed the test.

**My part:**
- I asked what M5, which had no E2E ticket, still needed. Claude checked the M5 specs for
  "left for #40" and found exactly three items; it also suggested switching the language with
  the header menu, so #29 is tested in a browser once.
- I asked to run the German test once locally in Romanian too: I had never checked Romanian by
  hand, and Claude had pointed out that its long words may break the layout as well. It found
  that the guest header ("Autentificare" + "Înregistrare") ends at 354 px: 9 px too wide with a
  classic scrollbar, 6 px to spare on a phone. I chose option A: keep German only in the test,
  no fix, a comment in #98. Romanian is not a main language of the site, German matters more,
  and on a 360 px phone nothing breaks.
- I asked how much the E2E tests alone cover, and for a detailed explanation of the `__str__`
  tests and of which E2E test covers which issue.
- I accepted the iterations, the "every GET page" list and the two languages of the chat test,
  because they repeat what I decided in the earlier E2E tickets (#28).
- I ran all the new tests in headed mode with a 500 ms delay and read the tests themselves.

**Learned:**
- How a test waits for HTMX polling without `sleep`: Playwright's `expect` retries until the
  text appears, and a JavaScript flag on the page proves it was not reloaded.
- Why 100 % coverage does not mean everything is tested: templates and JavaScript are not
  counted, and only a mutation check shows that a test really checks something.

## 2026-11-19 · #98 Docs sync — M6

**Task given to AI:** run `/sprint-docs` for M6: handle the 20 comments collected in #98 during
#35–#40 and check `docs/PLAN.md`, `CLAUDE.md`, `docs/SECURITY.md`, `docs/TESTING.md`,
`docs/mockups/README.md`, the specs and `README.md` against the board and the code.

**AI helped:** drafted a table "comment → proposal → why" and the changes per doc, then made
6 doc commits after my answers. SECURITY.md got two new sections ("Chat (#35, #36)" and
"Done, reviews and ratings (#37–#39)"), chat messages and reviews under "Personal data", chat
in "Translation (#31–#36)", and 6 new known limitations; the two limitations #37 fixed were
removed. A script checked that every linked file and test name exists. Checking against the
code found two gaps no comment named: the log lines "Job done" and "Review published" have no
test, and no test checks that the #37 / #38 emails hold no contacts; both are written down as
they are. It added 9 "Changed by / Kept by / Answered by" pointers to older specs, created
Stretch issue #165 for the chat line idea and replied under each #98 comment.

**AI failed:** a reviewer agent that saw only the comments and the diff, not the first AI's
conclusions, found 9 real errors, fixed in one commit (e67f7d7):
- The first pass checked only its new lines against the code. Older text that M6 had made
  false stayed: "cancel finds only open jobs" (since #37 also filled ones), the work-permit
  wording before #39, and `job-done.md` D7 / R8 "no email when a job is done", although
  `reviews.md` D5 itself says "Changes job-done.md D7".
- Language detection is not counted in the 300 translations a day and the chat has no message
  limit, so only the Console's spend limit caps a flood of messages; the draft suggested the
  chat was capped.
- Smaller ones: "the tests check the whole text" (they check parts), a link to the wrong file
  (`chat_writable` is in `jobs/models.py`), the "Mark as done" `confirm()` missing in two lists,
  "Romanian was checked by hand" where my comment said the E2E test was run in Romanian, two
  missing pointers.

**My part:**
- I asked for a separate agent to review the docs after the first AI had checked them: a
  second look without the first AI's conclusions. It found the 9 errors above.
- I added the chat message limit as a candidate to #91 (login rate limiting): the same counter
  in Django's cache could cap messages too.
- Of the two ideas from #35 and #38, the chat line "Cancelled by the employer" became Stretch
  issue #165, and rating a late cancellation stays in `reviews.md` D1 without an issue, as
  recommended: the chat line is the one I want first, and the rating needs new fields and
  one-way reviews, too big before the defense.
- A course task asks the README to answer what the project does, how to run it and why it was
  built this way, in six sections. I decided to do it once the project is finished, in #50,
  not now, so it covers M7 and M8 too, and the first screen must stay short.
- My idea: ADRs as a summary of the specs (374 decisions in 28 specs, the big ones hard to
  find). Written into #50: ~8 short ADRs that link down to the spec decisions, so there is no
  second source of truth.
- I kept the PLAN line of #50 under its old title: #50 will update it.
- I accepted the defaults for SECURITY (two sections by feature) and for the test gaps (only
  written down): #98 is a docs ticket, so code and tests do not change in it.

**Learned:**
- How an ADR differs from our specs and the PLAN Stack table: one short record per decision
  that is hard to undo and touches many tickets, with its consequences, linking down to the
  spec decisions.
- Why checking only the new lines is not enough: a sprint also makes old text false, and two
  facts that are each written down (detection outside the limit, no chat message limit) can
  be a risk only together.

## 2026-11-27 · #47 Demo seed data: employers, workers, jobs

**Task given to AI:** four days before the defense, review what is left on the board and
propose a plan. Then #47: a management command that fills the live site with demo data,
plus the footer line "test data only", moved here from #45.

**AI helped:**
- Reviewed the board (M7: 0 of 6 done, about one feature ticket a day, six M8 tickets needed
  for the defense) and offered three scopes with their cost: defense only, plus the map, plus
  GDPR.
- Explained why the free Render plan cannot run the command (no Shell, no pre-deploy) and the
  ways around it; that `DATABASE_URL` from the environment wins over `.env`; `read -rsp` to keep
  the address out of the screen and the history; how mentors see emails locally (console
  backend, the `runserver` terminal).
- Explained how Django finds a command (`management/commands/<name>.py`, `BaseCommand`,
  `add_arguments` / `handle`).
- Wrote the spec `docs/specs/demo-data.md` (D1–D17), 10 tests, the command, the footer and its
  translations; 23 mutations, each caught by its test. A back-translation agent found no errors
  in DE / PL / RO / TR.
- Drew job photos with Pillow, only when the database is on this computer, so the live site
  never gets a photo row without its file.

**AI failed:**
- The first phone numbers used `hash()`, which Python randomises on every run, and left an
  unused variable; the AI noticed it before running the tests.
- The data tables were long tuples; ruff (ISC004) warned that a missing comma would silently
  glue two descriptions together. Rewritten as dicts with field names.
- `footer-vertical` changed nothing on the screenshot: with `footer-center` daisyUI's names are
  the other way round; `footer-horizontal` stacks the lines.
- The first photos (one house, then three variants of it) did not show what the jobs are
  about, and the tiles looked like squared paper; I pointed both out.
- The logins test was written after the code and passed at once, so it is not test-first;
  three mutations show it guards the output.
- It tried to commit and push in one command when I had asked only for a commit; the
  permission check stopped it.

**My part:**
- Scope: I chose "defense only" and kept M7 open in its milestone instead of moving it to
  Stretch, so the board shows what was planned and what was not done. I moved #41 back to
  "Todo" (it was "In Progress" since 19 Nov with no commits).
- The demo heroes are my real accounts on the project's Gmail; my idea was two more workers,
  so the rejection and cancellation emails can be shown too.
- My idea: mentors run the project locally and need users and a flow to check (D15; the
  scenario goes into #49).
- I chose 8 tests over 13 after asking how many each option had: tests that count accounts,
  districts and languages break on every change of the content and protect nothing; the 8
  guard what can do harm (deleting other accounts, emails, translations, the transaction).
- I asked why the footer test uses German, understood that it proves the line is translated,
  and kept it.
- I asked for photos in the demo data, then for nicer ones, then for pictures of what the job
  texts say, then for a blue tile wall and a hammer.
- I asked for the command and the footer in separate commits: they are different features.
- I reviewed the RU and UK texts. Checked by hand locally: ran `seed_demo`, logged in as demo
  accounts, looked at ratings, photos and the footer.

**Learned:**
- How Django finds and runs a management command: `management/commands/<name>.py` in an
  installed app, a `Command` class whose `add_arguments` and `handle` `BaseCommand` calls.
- Why a reset command deletes by a marker inside one transaction: it can run again and again,
  touches nothing else, and a failure half-way leaves the database as it was.
- Why running locally against the production database still uses the local settings: only
  the rows go to Supabase, while files and emails would stay on my computer.

## 2026-11-27 · #46 Demo readiness on free plans: wake-up, Supabase not paused, manual backup

**Task given to AI:** make the live site safe for the defense on 1 Dec without paid plans:
no cold start in front of the jury, Supabase not paused, a manual `pg_dump` backup with a
tested restore, HTTPS checked. Context: free tiers only (my decision in #5), 4 days left.

**AI helped:**
- Measured the live site first: a 28 s cold start, http → https 301, certificate valid until
  2027-02-17, HSTS only one hour.
- Compared three ways to keep the site awake (by hand with an open chat tab, GitHub Actions
  cron, UptimeRobot) and explained the cost of cron: Render's 750 free hours per workspace,
  late scheduled runs, `/robots.txt` not waking a sleeping Render service, cron in UTC.
- Wrote `keep-awake.yml` and a `pg_dump` / `pg_restore` procedure through the `postgres:17`
  image that keeps the connection string out of the chat, shell history and process list.
- Restored the dump into a separate local database and checked it: row counts,
  `migrate --check`, the home page showing the same jobs as the live site.
- Explained what HSTS protects against (SSL stripping on public Wi-Fi) and why an hour is
  almost no protection; wrote the failing test, then raised it to a year.

**AI failed:**
- Its first restore command failed with `schema "public" already exists`: a dump made with
  `--schema=public` creates the schema itself. Found by the restore test; the empty schema is
  now dropped first, and the fix is in `CLAUDE.md`.
- `dropdb` refused because of one idle connection left after the server stopped; fixed with
  `--force`.
- Its first draft of the issue update had a wrong commit reference; it fixed it before
  posting.

**My part:**
- I chose the GitHub Actions ping over the AI's recommendation (wake by hand, keep a chat tab
  open): it works on its own, so the site stays awake while the mentors check it and at the
  defense. Before deciding I asked what it costs and whether it could get Render to block us,
  and checked Render's Billing page myself: 23 of 750 hours used, one service.
- I set the window: by day only (08:00–22:00) on 30 Nov, 1 Dec and 2 Dec, ~42 hours.
- I decided no pytest test for the workflow YAML; the evidence is a green manual run after
  the merge.
- My idea: an own custom domain. I left it for after the defense: it costs money and adds DNS
  risk four days before the defense.
- I ran `pg_dump` against production myself (the connection string never went to the AI),
  then opened the site on the restored database by hand and noticed the job photos were
  missing. I decided not to back them up: there is only test data anyway, and the backup is
  mostly for learning how it works. It is recorded as a known limitation.
- I asked why HSTS matters before accepting a year.
- I asked what "Supabase not paused" means when production works; after the explanation
  (pause after 7 days without activity) I accepted today's dump and live site as the evidence.
- I asked for the detailed dump and restore steps to be saved in my defense notes.

**Learned:**
- How the free plans of Render (sleep after 15 min, 750 hours a month) and Supabase (pause
  after 7 days) limit the app, and how one ping on a page that reads the database works
  around both.
- Why a backup only counts after a tested restore: the first restore failed on something the
  dump command alone never showed.
- What HSTS does that the http → https redirect cannot: the browser never sends the first
  plain http request.

## 2026-11-29 · #49 End-to-end manual test scenario, fix bugs

**Task given to AI:** write a full manual scenario (register an employer and a worker, post a
job, apply, accept, chat, done, review) in two languages, that also works on localhost without
keys, run it, and fix what it finds. Context: the defense is on 1 December, `seed_demo` (#47)
gives the background data.

**AI helped:**
- Collected the real path from the code (URLs, emails, button labels in `locale/de`, form
  fields in their order) and wrote `docs/SCENARIO.md`: a short story, part 1 (register →
  chat), part 2 (done → reviews), a table of fields and values for every form.
- Found that part 2 cannot be reached in one sitting: "Mark as done" appears only after the
  work is over (`Job.can_mark_done`), and a job cannot be posted in the past.
- Added a job that is over but not marked done to `seed_demo`, and the console explanation
  before the password question (spec R12–R13, D18–D19): failing tests first, then the code;
  7 of 7 mutations caught.
- Checked that the local database was really the Docker one before emptying it.

**AI failed:**
- Its first draft used Russian button labels from memory; 4 of them were wrong (found when it
  checked `locale/ru`). Later "Gefundene Helfer: 1 von 1" was wrong too, fixed after checking
  the template.
- Its first structure mixed three readers (mentors, the jury, the live demo) and repeated
  README's setup in a "For mentors" section; I rejected it (see My part).
- Its hero names (Thomas, Popescu) clashed with the `seed_demo` accounts; it noticed this
  itself when reading the seed code.
- It proposed moving the job's date in Django admin to reach part 2.
- My localhost run found four gaps in its steps: no word that `seed_demo` needs a second
  terminal, that "Job einstellen" is in the ☰ menu, that the part 2 job is in the "Besetzt"
  tab, and that the card shows the job type, not the description.
- It first put a real street with a house number in the example address; it replaced it
  with "Musterstraße 1".

**My part:**
- I decided to run both walks myself, by hand: the demo must not break in front of the jury.
- I chose to show part 2 on a prepared job instead of a "done at once" switch.
- I rejected the "For mentors" section: the word "mentor" must not appear. The scenario is
  like a portfolio for anyone interested, and it should first tell what happens, naturally;
  setup belongs to README (#50), which will link to the scenario.
- I changed the languages to German and English, the employer a German: mentors and the jury
  do not read Russian.
- I asked whether a story would look better than a list, then took the story: a story is
  remembered better.
- I asked for the worker to be a man (Mihai, not Ana): more realistic for a building site.
- I called the admin date change a workaround and asked for part 2 on generated data
  instead; then asked that `seed_demo` explain itself before the password and list the
  accounts it made, because nothing explained it.
- I asked for every form step as a table of fields and values in the hero's language, so it
  is fast to fill, and for a note at the end of part 1 that a job can be marked done only
  after its end date.
- I put the defense-morning checklist into my private notes, not into the repo.
- I had the local database emptied and walked everything on it as a new reader would, then
  walked the live site after a backup (#46), with the old test data of my accounts removed
  in admin, and checked the phone width, both themes and the language of every email.

**Learned:**
- Why a manual walk finds what E2E tests cannot: unclear steps, hidden menus, real emails
  and the real translator.
- How to get past a time-based rule with demo data instead of weakening the rule.

## 2026-11-30 · #50 Final docs: architecture diagram, ADRs, README, AI_LOG summary

**Task given to AI:** finish the project docs for the defense: ~8 ADRs that sum up the big
decisions and link down to the specs, architecture and data model diagrams, a README that a
first-time visitor understands (six sections from the issue), and a summary of the AI_LOG with
lessons learned. Context: issue #50 with the ADR candidates and the README sections, the
comments addressed to #50 in "Docs sync — M8" (#100), my presentation (#51) for the lessons.

**AI helped:**
- Found the spec decisions behind each ADR candidate (406 decision titles extracted with grep)
  and wrote 8 ADRs with an "Applied in" list of D-numbers; linked the PLAN Stack table to them.
- Drew the diagrams in Mermaid from the real code: services, one request through Django, the
  data model from `*/models.py`; checked every class, field and URL name it used.
- Rewrote the README: what this is, "no account or key needed locally", the run steps, what
  you should see, what is not built, where the decisions live; moved test details to
  `docs/TESTING.md` so nothing is said twice.
- Ran two agents: one that read all 3,400 lines of the AI_LOG and grouped the failures and
  catches for the summary, one that reviewed the docs against the code without seeing its
  conclusions.
- Found the #100 comments addressed to the README and applied them (`seed_demo` step, the M8
  polish, own domain), and listed the new docs in `CLAUDE.md`.

**AI failed:**
- The reviewer agent found four real errors in its docs: README said #41–#91 were "moved to
  Stretch" (they are in M7); ADR-0003 said "0 €, no card" although Claude got a prepaid $5;
  five `#decisions` anchors were broken (those specs have dated headings); `<pk>` in a Mermaid
  label would vanish. Also: `shown_text()` drawn in the wrong app, the "Confirm email" step
  missing, the Stack table still retelling the ADRs.
- In the first README draft it wrote "M8 done" (#51 and #100 are open) and "Sign up" (the
  button says "Register"); it found both itself before showing it.
- Its fix after the review put a `;` into a Mermaid note, which ends the line: "One request
  through Django" stopped rendering. I found it in the preview. It could not render Mermaid
  itself (`mermaid-cli` was blocked), so the reviewer and it only read the diagrams.
- The AI_LOG agent credited ADRs to me in #98; the log does not say so, it removed it.
- For the app diagram it misread my request twice (an import graph, then file-level
  variants) — see My part. In the side session: `translations` left outside the apps box, and
  a reversed photo arrow that broke the layout.
- When I said I still saw "VARIANT A", it first insisted the file had none; I was looking at
  an old edit shown in the chat.

**My part:**
- I rejected both of its app-diagram variants (all five apps' files; one app's files) and
  asked for the apps as boxes, like microservices inside Django. In a side session I made
  "How the apps work together" (one box per app, URL prefixes from `config/urls.py`, no
  templates or static, middleware and urls in one block, Supabase as one group) and checked
  every layout in mermaid.live; I caught `translations` outside the box, PostgreSQL and
  Supabase drawn apart, and `reviews` without a database arrow. I brought the "Inside an app"
  diagram myself. The C4 and class diagrams stayed in the chat. I wanted to show that each app
  owns its own part, like a microservice. But they all run in one process with one database
  (a modular monolith), so there is no need to deploy each "microservice" on its own: one
  deploy on one free Render server covers all five apps, and the apps call each other as plain
  Python, not over the network.
- I moved the admin account out of the run steps into "Optional": it is not needed to start
  the site.
- I asked to set the task board apart from the links: a section "How the work is organised"
  (board, CLAUDE.md, AI_LOG, tests), separate from "Where the decisions live".
- I removed gettext from "Before you start" (not needed to run the site), had the Tests
  section cut down because it repeated `docs/TESTING.md`, and noticed that the gettext
  install was easy to miss there.
- I asked for an independent reviewer agent for the README and the docs.
- I kept #41, #42, #44, #45, #91 in M7 instead of moving them to Stretch, as decided on
  27 November: the board shows what was planned and not done. The README says "planned in M7,
  not built".
- I asked to cut the Stack table down to links to the ADRs.
- I moved "What it does not do yet" to the end, before Status, although the issue lists it
  among the first sections: first what is done and how it works, then what is not done.
- I asked why `seed_demo` became step 7, and kept it there (one terminal, no second one).
- The course name is the one from my presentation; the Status says honestly that M7 was not
  built because I put the time into the defense.
- I read every ADR and the AI_LOG summary before the commits and checked the diagrams in the
  preview.

**Learned:** the difference between an ADR and a spec decision: a spec decision belongs to one
ticket, an ADR is one of the few decisions that are hard to undo, and it links down to the
specs instead of copying them, so there is one source of truth. And how Django apps work
together like services, but as a modular monolith: one process, one database, one deploy.

## 2026-12-08 · #171 Load a missing translation with HTMX after the page

**Task given to AI:** after the defense I asked what to take next and picked the ticket that
removes the wait for a translation. A reader whose language is not cached waited for Claude
before the page opened: usually 1–2 s, up to about 20 s. The job page, the employer's
applications, the chat and "Chats" all had this wait.

**AI helped:**
- Found that I had asked for a "Translating…" note on 2026-11-10 and dropped it then
  (job-translation.md D4, "Revisit when users notice the wait"). The new spec
  `translation-loading.md` changes that decision with a pointer, without rewriting it.
- Proposed reusing the trick of "Show original": the pending card loads the same page with a
  flag (`?translate=1`, later `?translate=<id>`) and takes its own block with `hx-select`, so
  there is no new view and no second copy of the access checks.
- Built it in three iterations (job page, employer's applications, chat + "Chats"), each with
  spec → failing tests → code commits: a cache-only `cached_translations()`, a new state
  `pending` in the one rule `shown_text()`, `query_id()` for `?original=` and `?translate=`,
  `functools.partial` instead of lambdas in loops. 1,664 tests green, 37 mutations caught.
- Explained the race with the chat's 4-second poll and gave me three options (A: pause the
  poll with `hx-sync`; B: no coordination; C: leave the chat as it was), with costs.
- For iteration 3, found the old tests that would break by a small experiment without a
  commit: code written, old tests fixed, code put aside, tests committed failing.
- Took 360 px screenshots of the "Translating…" state by holding the `?translate=` requests
  in Playwright; made local test data (`seed_demo`, three applications, a chat).
- Translated "Translating…" into 6 languages and had them back-translated by an agent that
  saw only the translations.

**AI failed:**
- A test checked that a German page has no English "Translating…" — it could never fail. It
  also guessed a German translation in a test. It found both before running them.
- It used `client.session_user`, which does not exist in Django's test client; the test run
  showed it.
- The Polish "Tłumaczenie…" read back as the noun "Translation…"; the back-translation found
  it, and it became "Trwa tłumaczenie…".
- One planned mutation (an id 0 for a non-number) was equivalent: it changed nothing, so no
  test could catch it. It replaced it with a real one.
- Its screenshot script failed three times (the Debug Toolbar covered the page, the first run
  filled the cache for the second, routes released in the wrong order), and a `pkill -f` hit
  its own shell.
- It wrote in my name in the spec, "I noticed the wait while recording the defense demo",
  and asked me to confirm it; it was true.

**My part:**
- I chose the ticket myself.
- I chose option A for the job page (the same page with a flag, not a small view per place).
  My criteria were simple code and usability before speed. For the applications I chose
  `?translate=<id>` per message with the same criteria. For the chat I chose B: no
  coordination with the poll, at the cost of a rare second call to Claude; the "Done when"
  item was changed for it.
- I asked for the spec in its own commit before the failing tests, as in my earlier tickets.
- I accepted its defaults D2–D9, D11, D12, D14, D15, and removing `translate_many()`, which
  had no caller left: they matched what I wanted.
- I decided not to retake `docs/mockups/built/`: the screens look the same once the
  translation has loaded.
- After the first iteration I asked for local test data (the site was empty: all demo jobs
  were in the past). I checked all three places by hand: the job page, the employer's
  applications (as Thomas) and the chat and "Chats" (Thomas and Taras).
- After the defense I stopped the per-ticket defense cheat-sheet step.

**Learned:** how `hx-trigger="load"` + `hx-select` loads one block of a page after it opens;
why a second HTMX request, not a task queue, on Render's free plan; and why a poll that
replaces a whole list can cancel a block that is still loading.

## 2026-12-09 · #172 Group the Django apps in an apps/ folder

**Task:** move the five apps into `apps/`, as the final review suggested, without changing
tables or the live database; then group the tests by level, then app.

**My decisions:** The `apps/` folder was my idea during development (in a session without a
ticket); Claude answered that apps in the root are Django's default and I let it go, until the
review asked for the same. I added the second iteration: tests in `tests/unit|integration/<app>/`
with shared code in `tests/support/factories.py`. It reverses #14, which rejected level folders,
but once the apps moved it was the logical next step: more ordered, easier to run and to find,
and what I wanted from the start. I chose one `"apps"` logger over three keys, which also fixed
the review log line that never reached Render. I asked for one commit per app instead of one,
because one commit had too many changes.

**What went wrong:** Moving the story plugin one folder deeper silently broke its path to
`stories.json`; Claude found it while looking for `__file__` paths, and a test now checks it.
Claude counted 5 shared test helpers; there were about 140 imports from other test files, plus
one by a string path.

## 2026-12-10 · #177 Integration tests act through a Visitor instead of the shared test client

**Task:** I asked how a test framework with Page Objects and action classes would look for our
"straight" tests; after two experiments, move every integration test to one helper, `Visitor`.

**My decisions:** Page Objects for the E2E tests I tried on one file and dropped: the tests got
no shorter and files were added; worth it only with more E2E tests. The `Visitor` I kept, and
before publishing the issue I asked to try it on a second file first. I chose `get` / `post` by
URL name with a few named actions (option C) and kept the URL name a string rather than my idea
`get().job_detail(…)`: the same style as `reverse()` and `{% url %}`. When the "3+ tests" rule
for actions would have given ~20 methods, I changed it to "only where it hides the form's field
names". I asked to name visitors by role, not by person: `as_ivan.get(…)` did not say who Ivan
is and the test was hard to read. Tests of logging in itself keep pytest's `client`.

**What went wrong:** The converter script Claude wrote broke tests several times: an import put
inside a multi-line import, `job.pk` turned into `data=`, URL names in variables and `admin:…`
names sent as paths, a login over several lines missed so the request went as a guest, and a
new guest per request broke login flows; each was caught by failing tests or ruff, and the
files were reverted and converted again. Two login tests with `reverse('login')` in single
quotes slipped through and were fixed by hand. An interrupted mutation run left a template
broken; Claude found its backup and restored it. The PR description first said 72 files and
~400 lines; checked against the diff, it was 54 and 385.

## 2026-12-11 · #41 Job places: district and town centres, search by postcode

**Task:** I asked to discuss #41 "Geocode job address (Nominatim)"; it became job places with
fixed centres, towns around Munich and a search by postcode or name, in three iterations.

**My decisions:** I asked what the coordinates are for and, as a district is only a few km
across, chose the district's centre instead of geocoding the address. Combining postcode and
district in one searchable field was my idea. I saved towns as the job's place, against
Claude's recommendation to keep them as "outside the city": I wanted a worker to see the
distance outside the city too, and that needs a marker, which "outside the city" does not
have. I chose Landkreis München plus the main towns of the Munich region. I questioned keeping
the centres in code ("is it hardcode?") and accepted it after the cost of a table was shown;
`District` became `Place`. I chose one search field over a list with result buttons, then
found ~100 lines of JavaScript too much for one field and moved the search to the server with
HTMX. I did not take Claude's recommendation of an E2E test in this ticket and added the M7
test ticket #179 instead: E2E tests belong in a milestone's test ticket by our flow; I do not
remember why M7 had none. I kept a postcode leading to every place it lies in.

**What went wrong:** The first plan, hiding options inside a `<select>`, does not work on an
iPhone; Claude saw it before any code. The rename script missed the field definitions, so
Django did not start; ruff sorted the import of a not-yet-written module as third-party; an
old E2E test broke because the list became hidden; a mutation showed `strip()` untested. The
built screenshot showed the district list under "8136": htmx dropped the typed query while
the focus request was in flight, fixed with `hx-sync="this:replace"`. The "every postcode"
item had no test until one was added after CI.

## 2026-12-13 · #42 Job map with Leaflet + "near me" filter

**Task:** I asked to do #42: a map of the jobs and a "near me" filter; it grew into three
iterations: "Near me" in the filters, a radius around a chosen place, the map at /jobs/map/.

**My decisions:** I chose to compute "near me" on the server, with the point rounded to ~1 km
in the URL: the logic stays in Python, checked by unit and integration tests, as with the
place search of #41 (`job-places.md` D17). I chose a separate map page with List / Map tabs:
above the list there is little room already, and the filters take too much of it. I chose
one marker per place with its number of jobs: a job's point is its place's centre, so that
is what the map shows. In my manual check the laptop located me in another city, and the
list was empty; I asked whether a phone would also get a wrong point, and proposed a radius
around a district or postcode chosen in the filter instead, because the logic (the place
centres and the search of #41) was already there. I added the Ottobrunn demo job, the
candidate from #41. I decided to check "Near me" on a phone on Render after the merge, since
the browser gives the location only over HTTPS. The other defaults (radii, distance to the
place's centre, Near me wins over a place, one shared search script) I accepted.

**What went wrong:** The first code imported `RegexValidator` from `django.forms`, where it
does not exist. Mutation checks found a missing boundary test (`<=` at exactly 5 km), a dead
`or DEFAULT_KM` and an untested label; an old #41 test would have passed without its check.
The screenshots showed "Sendling · 0.0 km" for the chosen place itself and a number off
centre in the marker (Leaflet's own CSS). CI failed on an old E2E test: the filter got a
second field labelled "Location"; Claude had run only the screenshot E2E locally, not all.
The spec and a test named the city where the laptop placed me; found while writing this
entry and replaced.

## 2026-12-13 · #44 Account deletion and personal-data export (GDPR)

**Task:** I asked to do #44: download one's data as JSON and delete one's account; three
iterations: the export, the deletion, translations.

**My decisions:** I chose to delete everything by CASCADE instead of anonymising: less code,
and it fits data minimisation; the other side's loss (chats, both reviews) went into the spec
as a limitation. I chose the export rule "everything the user sees on the site, no more",
photos as links, and the password as the confirmation. Claude offered to block the deletion
while an accepted job is ahead; I asked that the page say why and link to each job, so the
user can cancel or withdraw there. Asked why tests came after the code, I kept the CLAUDE.md
order (only unit tests first) instead of writing integration tests before the pages. I
reviewed RU and UK and agreed to change the English of one ambiguous string.

**What went wrong:** Spec D11 said the URLs work for a user without a role, but
OnboardingMiddleware redirected them; found while writing the view, fixed in the middleware.
D6 missed a job marked done on its own day. Mutation checks found four tests that guarded
nothing (another employer's jobs, the date order, logout, a link the menu also had). The
worker's page promised to delete "your jobs"; seen on the screenshots. Back-translation found
"your reviews" ambiguous in the English source itself.

## 2026-12-14 · #45 Admin panel for moderation: block user, remove job

**Task:** I asked to do #45: moderators remove jobs and block users in the admin; it grew
into five iterations: removing a job, blocking, appeals, search / reviews / one photo,
translations.

**My decisions:** I chose a reason from a fixed list that the user reads, and a note only
moderators see, after comparing how Facebook, Google, Reddit and Kleinanzeigen do it; with it
came appeals: `/blocked/` after the right password and a form on the removed job's page. I
kept appeals in this ticket: I thought it was a small task that belonged to it. Blocking and
removing keep the rows. My own requests: the block reason as a column and a filter in the
user list, and the employer in the job list ("it is not clear who published it"). Claude
proposed the job search around user complaints; I asked how a moderator gets one, there is no
such feature, so the "Report" idea went to Docs sync and the search stayed on email and
address. I chose to hide a review instead of deleting it, so its author cannot rate again,
and "обжалование / оскарження" for "appeal". Every decision got its own spec commit.

**What went wrong:** The ticket was sized M; with 31 decisions and five iterations it is an
L, mostly because of the appeals, which were not the small task I expected; I changed its
Size on the board. The test for deleting one photo in the admin found a bug from #64: the
row went, the file stayed in the storage (the form re-prepared stored photos under a new
name); fixed, and the production bucket goes to Docs sync. Mutation checks found redundant
code three times (two checks on the appeal pages, `or None` in the admin column). The appeal
decision reused the application's "Принята", wrong gender for "обжалование"; found while
reading the `.po` diff. Back-translation showed the German "Schwarzarbeit" narrower than
"Illegal work"; I chose "Illegale Arbeit".

## 2026-12-14 · #84 Logo, icons and images

**Task:** a logo and favicon, an icon set, a landing page at `/` with a hero photo, a page
weight check and the image licences, in four iterations.

**My decisions:** The landing page was my idea, after profistudis.de. I chose Tabler Icons
over Claude's Lucide: I liked them more. The colour rule (theme colours only, guarded by a
test) came from my question about colours outside the theme. I generated the logo, the
worker drawing and the hero photo in Gemini myself; I tried Gemini's palette on the whole
site locally and went back to ours, because I did not like how the site looked in it. After
the screenshot where only "Chats" had an icon, I chose an icon on every menu item, since the
rows looked uneven. I chose the logo's mark as the "No photo" placeholder, to keep one style
and because I liked the logo more, and a pin before the district, because the line above it
starts with the job type's icon and it looks better that way. The job list kept the URL name
`home` at `/jobs/`: renaming it would have touched too many places. I noticed the landing
page said almost nothing about translation and nothing about the chat in different
languages; a block "Speak your language" was added. The licence table in the README was too
long next to its other sections, so I had it cut to two lines.

**What went wrong:** Claude's first landing text said "Workers and employers use the same
account", which is false (an account has one role); Claude caught it before showing the
draft. The spec claimed the old tests would stay as they were after the move to `/jobs/`;
8 integration tests and 3 E2E tests wrote the path `/` and needed new paths, and the
built-screenshot script would have saved the landing page as the job list. The icons on
"Log in" / "Register" from iteration 2 made the guest header wider than 360 px in German and
Romanian on every page; found on the landing page screenshots, fixed by showing them only
from 400 px. makemessages guessed wrong fuzzy translations ("Get accepted" → "принято
рабочих"), fixed by hand; back-translation found the German "Tipp" (a hint, not a tap). A
mutation check showed a test passing with "Post a job" pointing at the login page: its regex
matched across two links.

## 2026-12-14 · #132 Own 404 and 500 pages on base.html

**Task:** own 404 and 500 pages on `base.html` with a link back to the job list, with
Django's built-in error views only.

**My decisions:** on the 500 page I kept only the logo, because Django renders it without
the request; I rejected our own `handler500`. The 404 page keeps the full header, so a lost
user can go on from there. I wanted to cover every error, so I added `403.html`,
`403_csrf.html` and `400.html` (405 and errors in HTMX requests need code: ideas in #100);
the 400 text names its one real case, more than 100 files. Tests must be independent and
must not affect each other, so a language left on by one test is reset by a shared fixture
for all of them; I had the run time measured (+0.07 s). I kept the Polish and Turkish back
buttons in the same form as the existing ones.

**What went wrong:** the first tests passed without the page's `<h1>` (`<title>` repeats the
text); a mutation check found it. The 400 test showed the 400 page crashing into a 500: our
two context processors read `request.user`, which a request with a foreign `Host` never
gets. Running the error tests with others showed a German form label in a unit test: a
language left on by an earlier test, also by the #47 footer test.

## 2026-12-14 · #193 Logo: the hard hat alone, without the sledgehammers

**Task:** the logo in the browser tab was so small that it was hard to tell it is a hard
hat; remove the sledgehammers and make the hard hat bigger.

**My decisions:** I looked at every step locally before deciding. I rejected changing
only the favicon, tried a bigger header with the old logo, and then chose the hard hat
alone everywhere, the "No photo" placeholder included: even at 56 px the hammers made it
hard to read on a laptop. The 28 px logo on a phone was too small for me, so I kept 40 px
and put the word in two lines, "Bau" above "Helfer", without a hyphen (I compared both),
on every width, so the logo is the same on every screen. "BH" on a phone was just an
experiment; Claude pointed out that in German it means a bra. I asked for a smaller logo
on the laptop when it touched the button's edges.

**What went wrong:** I asked to check the phone; the screenshots showed that with the
40 px logo a logged-in user's header did not fit at 360 px: the logo went past the left
edge and the word ran into "EN". The E2E test then showed the German guest header 12 px
too wide: the desktop browser in the test keeps 15 px for the scroll bar, which a phone
does not. The test of D20 found a stray space at the end of the logo's path that made it
differ from the placeholder's.

## 2026-12-14 · #191 Job list on laptops: the map next to the list

**Task:** on a laptop the job list stood shifted to the right of where every other page
stands, and the map was a tab away; put the map next to the list.

**My decisions:** I noticed the shift myself, comparing the list with "My jobs" and "My
applications". I rejected the filters above the list (half of the screen empty) and came
up with filters on the left and the map on the right, so a laptop needs no tabs. In the
local draft I asked for the middle column to stay fixed at the standard width of the
other pages and the sides to adapt, chose 1366 px as the threshold and made the map
lower. I chose the map of the current page, not of all found jobs. Then I wanted the
header's logo aligned too: I tried the header at the content's width, then over the
filters, and asked for the menu to end at the map's edge, so the logo does not jump
between pages.

**What went wrong:** in the draft the map ended up under the filters: Tailwind puts
`min-[1366px]:` before `lg:` in the CSS (px and rem are sorted apart), found on the
screenshots; a named breakpoint in rem fixed it. CI failed on the translation check: the
map's strings had moved to a new partial, so the `.po` files' locations changed, which
the local test run does not check.

## 2026-12-24 · #176 Keep the live site awake with cron-job.org instead of GitHub Actions

**Task:** replace the GitHub Actions ping from #46, which GitHub hardly ever started, with
cron-job.org, so the live site and its database stay awake.

**My decisions:** I had chosen cron-job.org before the ticket; I accepted pinging `/jobs/`
instead of `/`. When the pings got 503, I suggested a custom request; the test with
cron-job.org's User-Agent showed the headers were not the cause. I chose to ping 24/7
(744 of 750 free hours, my only Render service) and to wait a full day for the evidence
instead of closing early. When that failed too, I rejected all ping options, including
the recommended GitHub Actions request for the database: every attempt had failed, and
reading about it online I found this is a known problem whose reliable fix is a paid plan.
I asked how to deploy differently, then moved that to Stretch and merged only the deletion
of the old workflow: with all the checks the ticket had already taken a lot of time, and
in a learning project I chose to focus on the remaining tickets.

**What went wrong:** the issue assumed the home page reads the database, but since #84
`/` is a landing page that does not; found by reading the view before setup. AI expected
only the first morning ping to fail, but cron-job.org never woke the sleeping server
(503). Its first explanation, a paused Supabase failing `migrate` in the start command,
was wrong: I had used the site the day before. Two `curl` tests then ruled out the
timeout and the User-Agent. 24/7 did not help: after a day Render stopped the server
without a deploy, cron-job.org could not wake it and disabled the job. The search found no
free EU host without a card that does not sleep.

## 2026-12-25 · #91 Login rate limiting: slow down password guessing

**Task:** limit failed logins, password reset emails and, from the issue comment of #98, chat
messages, with counters in Django's cache and no new dependency.

**My decisions:** I chose LocMemCache over a database cache or a model, with a test that
production runs one gunicorn worker. I accepted 5 failures per email and 30 per IP for
15 minutes (the IP limit softer because workers share mobile and dormitory IPs), the leftmost
`X-Forwarded-For` address with a manual check on Render after the deploy (its docs do not say
how the proxy treats the header), and a block message without an "attempts left" warning.
I took the chat limit into the ticket as a second iteration, but lowered Claude's 20 a minute
and 200 a day to 10 and 100: a chat about one job needs fewer than 100 messages a day, and
the demo does not need more. `docs/SECURITY.md` waits for the Docs sync.

**What went wrong:** Claude first drafted a sliding period, which would have kept a worker
who chats every day in the 100-a-day count forever; it found this re-reading the spec before
I accepted it. The mutation check found two tests that guarded nothing: "refused tries are
not counted" could not fail with a fixed period (rewritten through the IP counter), and no
test had both chat limits used up at once (one mutant had first looked caught because it
also swapped the messages). `makemessages` re-wrapped the iteration 1 translations later,
which would have failed CI; found before the push.

## 2026-12-25 · #73 Error monitoring on production with Sentry

**Task:** report production errors to Sentry on the free plan, with a new dependency
(`sentry-sdk`) decided first, DSN from Render, nothing sent from local runs or CI.

**My decisions:** I chose Sentry over Render's logs alone and Django's `mail_admins` because
it groups the same error and emails me once about a new one, where `mail_admins` sends an
email for every error. I picked the EU region and skipped the GitHub integration. Claude
recommended turning off everything in the SDK's data collection that may hold personal data;
I kept the defaults for now, because this is a test project without real users' data and I
want to see first what Sentry shows. The switch and when to revisit it (before #183) are in
spec D3. For the same reason I turned on tracing for every request. The live check is a
permanent `/sentry-check/` for superusers, since Render's free plan has no shell. After the
PR was ready I had the idea of our own `SentryCheckError`: a check in Sentry must not look
like a real bug (spec D10). I checked it locally against the real Sentry with a separate
key, deleted afterwards: the error and the alert email arrived.

**What went wrong:** Claude explained `send_default_pii` and `include_local_variables`,
which the issue also named, but sentry-sdk 3.1.0 has neither; it found this reading the
SDK's source after installing it, and the "Done when…" item was rewritten. ruff formatted
the Python example in the spec and turned the dict into a tuple; seen in the pre-commit
diff. The first 404 tests passed without the page (`Resolver404` is an `Http404`), found
when checking that the new tests fail. The mutation check found that the test helper
imported and then reloaded `production.py`, running it twice, so a test failed when it ran
first. Claude also wrongly said the region shows in the Sentry URL.

## 2026-12-25 · #179 E2E tests (Playwright) and coverage review for M7

**Task:** E2E tests for the M7 flows (the place search of the job form, the job map and
"Near me"), a review of M7's coverage, and fixes for the bugs it finds.

**My decisions:** Claude offered to add browser tests for account deletion and moderation;
I kept only the two flows of the issue, because the others have no JavaScript and already
have integration tests. The issue promised ↑ / ↓ / Esc in the place search, but the spec
has only Enter and Tab + Enter, so I changed the issue to match what was built. The bug the
review found got no issue of its own, because it is small: I fixed it in this branch in
separate commits and rewrote the "Done when…" item to say so.

**What went wrong:** I ran the new tests with `--headed`, and the "location refused" test
failed: Chromium gave the position without the permission. Claude had relied on headless
behaviour and changed the test to refuse inside the page. Two of the first E2E tests
survived their mutation check (an empty form hid a sent Enter; without JavaScript the search
field has no "Location" name) and were fixed. A test from #191 failed in random order: the
lists sorted jobs at the same time in no fixed order, so a job could stand on two pages of
the list. Two of the four reproducing tests passed with the bug and were dropped.

## 2026-12-25 · #99 Docs sync — M7

**Task:** turn the 31 comments of the sprint into doc changes with `/sprint-docs` and check
the docs against the board and the code.

**My decisions:** I took every recommendation. I fixed the M8 parts of the milestone list
and the README now, because the new milestones were carried over from the last sprint; the
project structure stays for #100. The "Report" button became a new Stretch issue #201, not
M10, because the goal of M10 is the portfolio. I checked the orphaned photo files in the
Supabase bucket myself instead of opening an issue, because there are few photos and it is
too small a task for one: 6 files had no row, and I deleted them. One gunicorn worker became
ADR-0009, because it limits how the site can scale.

**What went wrong:** the comments were partly out of date: one named a test that #42 had
removed (`test_search_is_for_employers_only`), one put the footer line in #45 (it came with
#47), and the plan comment gave other due dates for M9 and M10 than GitHub (I kept GitHub's).
Claude checked every named test and file with grep before writing them in. A draft line
in `docs/SECURITY.md` kept `?district=moon`, although the filter field is `place` since #41;
found while checking the form.
