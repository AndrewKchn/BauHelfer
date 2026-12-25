# BauHelfer

Django job board for construction labourers in Munich. ReDi School final project: Claude writes
code, the student reviews it, decides and defends it. Plan, data model and milestones:
[docs/PLAN.md](docs/PLAN.md) — read it instead of guessing.

## Commands

```bash
uv sync                                  # install dependencies
uv run pre-commit install                # once per clone: ruff runs before every commit
uv run playwright install chromium       # once per clone: browser for the E2E tests
sudo apt install gettext                 # once per machine: makemessages / compilemessages
docker compose up -d                     # start PostgreSQL (needed for runserver and tests)
uv run tailwindcss -i tailwind/input.css -o static/css/app.css --watch   # rebuild CSS on change
uv run python manage.py runserver        # dev server (settings: config.settings.local), with
                                         # Django Debug Toolbar on every page (DEBUG on)
uv run python manage.py makemigrations   # after model changes
uv run python manage.py migrate          # after makemigrations and after pulling main
uv run python manage.py seed_demo        # demo accounts on @demo.example + jobs; asks for
                                         # their password; run again to reset (#47)
uv run python manage.py makemessages -a --add-location file --ignore "tests/*" \
  --ignore "*/tests/*" --ignore "static/*" --ignore "media/*"  # after changing UI strings;
                                         # CI runs it too and fails if locale/ changes
uv run python manage.py compilemessages --ignore .venv   # after editing locale/*/django.po;
                                         # commit .po and .mo together (tests check both)
uv run pytest                            # all tests, E2E included
uv run ruff check . && uv run ruff format .

# Manual backup of the live database (#46). Our tables only (schema public); photos are in
# Supabase Storage, not in it. Run `read` alone, then paste DATABASE_URL (not shown).
# The dump holds personal data: keep it outside the repo.
read -rs DB_URL && export DB_URL
mkdir -p ~/bauhelfer-backups && docker run --rm -e DB_URL postgres:17 sh -c \
  'pg_dump --format=custom --schema=public --no-owner --no-privileges --dbname="$DB_URL"' \
  > ~/bauhelfer-backups/bauhelfer-$(date +%F).dump; unset DB_URL
# Restore test into a separate local database, never into bauhelfer. The dump creates
# schema public itself, so the empty one goes first. Drop it afterwards: dropdb.
docker compose exec -T db createdb -U bauhelfer bauhelfer_restore
docker compose exec -T db psql -U bauhelfer -d bauhelfer_restore -c "DROP SCHEMA public CASCADE"
docker compose exec -T db pg_restore -U bauhelfer --no-owner --no-privileges --exit-on-error \
  -d bauhelfer_restore < ~/bauhelfer-backups/bauhelfer-<date>.dump
```

Copy `.env.example` to `.env` before the first run.

## Structure

- `config/settings/` — `base.py` (shared), `local.py` (dev; adds Django Debug Toolbar except
  under pytest), `production.py` (Render)
- `templates/` — Django templates; every page extends `base.html` (a test checks it)
- `tailwind/` — `input.css` (with our light/dark themes) + `daisyui.mjs` + `daisyui-theme.mjs`,
  built into `static/css/app.css` (not in git)
- `static/` — `js/htmx.min.js` and `leaflet/` (downloaded, served by WhiteNoise, no CDN);
  `js/place_search.js` (ours: the place search of the job form and the job filters, #42)
- `locale/<lang>/LC_MESSAGES/` — `django.po` (translations, edited) and `django.mo` (compiled,
  also in git, so Render needs no gettext) for DE, RU, UK, PL, RO, TR; none for English,
  the language of the code (`docs/specs/i18n.md`)
- Downloaded third-party files, never edited by hand: `tailwind/daisyui.mjs` and
  `tailwind/daisyui-theme.mjs` (daisyUI 5.7.47, both from the same release, used only while
  building CSS), `static/js/htmx.min.js` (HTMX 2.0.10) and `static/leaflet/` (Leaflet
  1.9.4: `leaflet.js` with its `.js.map`, which collectstatic needs, `leaflet.css`,
  `images/`, `LICENSE`; from the npm package, checked against its sha512, #42) and
  `templates/icons/` (Tabler Icons 3.58.0: only the outline icons we use and `LICENSE`, from
  the npm package, checked against its sha512; put into pages by `{% icon %}` from
  `apps/jobs/templatetags/icons.py`, #84). Marked `linguist-vendored` in `.gitattributes`.
  To update: download the new release file over the old one, change the version here and
  in `docs/PLAN.md`, rebuild CSS, run the tests.
- `docs/PLAN.md` — plan; `docs/AI_LOG.md` — log of AI-assisted work; `docs/SECURITY.md` —
  what is protected, where, which tests check it, known limitations
- `docs/adr/` — architecture decision records: the big decisions, each linking down to its spec
  decisions; a changed one is superseded by a new record, never rewritten (#50);
  `docs/ARCHITECTURE.md` — Mermaid diagrams of services, apps, one request, data model (#50);
  `docs/SCENARIO.md` — the manual end-to-end scenario (#49)
- Tests: `tests/unit/<app>/` and `tests/integration/<app>/` by level, then app (`project/` for
  checks of no app: settings, layout, deploy); `tests/e2e/` for Playwright; `tests/support/`
  for shared test code (factories, fakes, the story plugin), never imported from a test file
  (#172, see `docs/TESTING.md`); in it `visitor.py`: an integration test acts as a user
  through `Visitor(user)`, named by role (`as_worker`), with `get` / `post` by URL name;
  tests of logging in itself keep pytest's `client` (#177)
- `docs/specs/` — specs for complex tickets, written and decided before the failing tests
  (first: `onboarding.md`, #10); every decision says when to reopen it ("Revisit when …").
  A decision is never rewritten: when a later ticket changes it, the old one gets a pointer
  ("Replaced by …" / "Changed by #N") to the new one (#96)
- `docs/mockups/` — frozen phone mockups of the planned UI (PNG + `README.md`: screen → tickets),
  saved in #122; `docs/mockups/built/<screen>.png` — the same screen as built (#19)
- `apps/` — the Django apps, one folder per feature: `accounts`, `jobs`, `chat`, `reviews`,
  `translations` (#172). Imported as `apps.jobs…`; each keeps its short label (`jobs`), which
  names its tables and migrations, so `AUTH_USER_MODEL` stays `"accounts.User"`

## Conventions

- Code, comments, docs, issues and commit messages in English.
- Every UI string is wrapped in `gettext` / `{% translate %}`; from M5 also translated into all
  7 languages (DE, EN, RU, UK, PL, RO, TR), as in #30: the glossary and polite address of
  `docs/specs/translations.md`, RU / UK reviewed by the student, DE / PL / RO / TR checked by
  back-translation (an agent that sees only the translations), all plural forms. A script
  that fills `.po` files (e.g. with `polib`) rewraps long lines differently from gettext: run
  `msgcat --width=79 -o <file> <file>` on each `.po` before `makemessages`, so only the new
  strings change.
- No secrets or personal data in the repo — it is public.
- Keep it simple: Django built-ins first, no new dependency without asking.
- Every method that overrides a parent method — including a mixin method that overrides one in
  the class it is mixed into — is marked `@override` (`from typing import override`, never
  `django.utils.translation.override`), so framework hooks stand apart from our own methods.
  Not for `__init__` and `__str__`, and not for methods Django finds by name without a parent
  version (`get`/`post` on `View`, `clean_<field>`).
- Every `order_by` of a list ends with a unique key (`"pk"`): PostgreSQL returns rows with the
  same values in any order, so a page could repeat one row and miss another (#179,
  `docs/TESTING.md`).
- Texts published in the student's name — issues, comments, PR descriptions, `docs/specs/` —
  are in the first person ("I chose…"), never "the student". Specs mark who decided:
  "(mine, date)", "(Claude's default, accepted)", "(Claude's recommendation)".

## Testing levels

1. Unit tests first (TDD). The student reads them; commit them failing: "Add failing tests for …".
2. Implementation until the tests pass.
3. Integration tests with the Django test client.
4. E2E (Playwright, `tests/e2e/`) only in the per-milestone test tickets.

Every new test is mutation-checked: break the code it guards, see it fail, undo only that file
(pitfalls in `docs/TESTING.md`).

Every test file: docstring starting `Unit tests:` / `Integration tests:` / `E2E tests:` and
`pytest.mark.story(N)` in `pytestmark` (a test from another ticket gets its own marker). Every
test: docstring = short line (the title in the Allure report) + numbered steps ending with
`Expect: …`. Missing ones stop the run (`tests/support/story_labels.py`).

## Working with the student

- The student is new to Django: explain each part as it is written.
- Offer real choices; the student decides. A real fork (2–3 options with different costs):
  name the decision in plain words, let the student give their criteria, then show the options
  as a table "option → cost" (how it looks, code, mockup fit, what breaks), and only then
  recommend against those criteria. A small choice (a label, a colour) gets a default the
  student can object to. Record when they reject or
  change a suggestion — it goes into `docs/AI_LOG.md`.
- Never commit, push or open a PR without an explicit "yes". Never merge. Exception, agreed
  in #11: the draft PR of step 5 below is opened without asking (its commits were approved).

## Ticket workflow

1. `gh issue view N`; check it is not blocked (`gh api repos/AndrewKchn/BauHelfer/issues/N/dependencies/blocked_by`).
2. `gh issue develop N --checkout`; move the card on the "BauHelfer" board to In Progress
   and set its `Kind` (Feature / Infra / Process, see `docs/PLAN.md`) if empty.
3. A ticket with screens: compare them with `docs/mockups/` before the spec; every difference
   becomes a spec decision. Then tests → code → tests, as above. Separate commits: the spec
   (and every later spec change, even one decision added mid-iteration, before the failing
   tests it leads to), failing tests, then implementation, then any fixes or integration
   tests. Docs are not edited in the ticket, except `CLAUDE.md`:
   if the ticket makes it wrong (commands, structure, conventions), fix it in the same branch.
   - A reversible decision is tried, not argued: a small experiment without a commit first.
   - A big ticket grows in iterations in one branch and one PR: one spec section per
     iteration, each with its own tests → code → tests commits, and an "Iterations" block in
     the issue next to "Done when…" (one checkbox per iteration with its decisions and
     commits, ticked after them).
   - When a spec decision changes a "Done when…" item, propose the issue edit right away
     (posted after "yes").
   - After every iteration that changes a page, Claude makes screenshots at 360 px in both
     themes before the commit, and the student looks at them. A ticket that changes a screen
     from `docs/mockups/` ends with one screenshot of it at 390 px, light theme, full page,
     test data only, overwriting `docs/mockups/built/<screen>.png` before the AI_LOG commit
     (`uv run pytest tests/e2e/built_screenshots.py`; a new screen adds a line there).
   - Only when a ticket connects an external service (storage, mail, maps…): before the spec,
     check for a payment card, the free limits and an EU region; secrets never in chat or
     screenshots, a separate key for the local check, deleted afterwards (Claude appends
     empty variables to `.env` without reading it); production env variables on Render
     before the merge; one manual check against the real service, its result in the PR's
     "How to test".
4. Draft one comment per item for the sprint's "Docs sync — Mx" issue: a new idea, an open
   question, a doc change needed, or a security / personal-data change (linked to its code and
   tests, for `docs/SECURITY.md`). Show them; after "yes", post them with `gh issue comment`.
5. Push the branch and open a **draft** PR (`gh pr create --draft`, `Closes #N` in the body);
   wait for CI (`gh pr checks --watch`).
6. When CI is green, tick every "Done when…" item that has evidence (test, commit, CI run) in
   the issue (`- [ ]` → `- [x]` via `gh issue edit`) without asking again, then show the list
   with its evidence. An item without evidence stays unticked and is raised with the student.
   Closing the issue does not tick them.
7. Run `/ai-log`: drafts the AI_LOG entry, short since #172 (task, my decisions, what went
   wrong; see `docs/AI_LOG.md`); the student edits. The PR has no "AI usage" section: the
   AI_LOG entry is the record.
8. After "yes": the AI_LOG entry goes in its own last commit ("Add AI_LOG entry for #N"),
   push, then `gh pr ready`.
9. The student merges on GitHub with "Create a merge commit" (squash is disabled to keep the
   separate commits); the branch is deleted and the card moves to Done automatically.
   `main` is protected: no direct pushes, every change goes through a PR.

## Sprint end

The last ticket of every milestone is "Docs sync — Mx" (#94–#100). It follows the ticket
workflow above; instead of tests → code, run `/sprint-docs`: it turns the issue's comments and
the sprint's work into a draft of doc changes, and the student decides. After its PR is merged,
close the milestone (GitHub does not): `gh api -X PATCH repos/AndrewKchn/BauHelfer/milestones/<number> -f state=closed`.
