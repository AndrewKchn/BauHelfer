# Spec: own 404 and 500 pages (#132)

Status: **agreed**. I decided the question on 2026-12-14, before any tests.

## Goal

With `DEBUG = False` on Render, a wrong address or an old shared link shows our own page in
the site's layout, with a way back to the job list, not Django's bare "Not Found" or
"Server Error (500)".

Django shows these pages itself: with `DEBUG = False` its built-in views `page_not_found`
and `server_error` render `templates/404.html` and `templates/500.html` when they exist.
`page_not_found` renders with the request, so the 404 page gets the full header.
`server_error` renders with an empty context on purpose (the error may come from the
database): no `request`, no `user`, no CSRF token.

## Requirements

R1. `templates/404.html` extends `base.html`: a heading, one line of text and a link to the
    job list (`{% url 'home' %}`, `/jobs/`). The header is the usual one (menu, language).
R2. `templates/500.html` extends `base.html`: a heading, one line of text and the same
    link. Its header shows the logo only, without the menu and the language switcher (D1).
R3. `base.html` puts the language switcher into its own block, `{% block language %}`, so
    the 500 page can leave it empty; every other page is unchanged.
R4. Django's own handlers are used; no `handler404` / `handler500` in `config/urls.py` (D1).
R5. Every UI string is wrapped in `{% translate %}` and translated into all 7 languages.
R6. Each page sets its `{% block title %}`.

## Out of scope

- 403 and 400 pages: Django's defaults stay (rare: a CSRF failure, a bad request).
- Reporting errors anywhere but Render's log (#124 already logs the traceback).

## Acceptance criteria (→ tests)

AC1. With `DEBUG = False`, an unknown address answers 404 with our page: its heading and a
     link to the job list, in the `base.html` layout.
AC2. A logged-in worker gets the 404 page with the usual header (the menu is there).
AC3. A view that raises answers 500 with our page: its heading and a link to the job list.
AC4. The 500 page has no menu, no "Log in" / "Register" and no language switcher.
AC5. Both templates start with `extends "base.html"` (the existing check of every page,
     `tests/integration/project/test_base_layout.py`).
AC6. The 404 page is shown in the visitor's language (German as an example).

## Limitations

- If `base.html` itself fails to render (a broken template tag), the 500 page fails too
  and gunicorn answers with its own bare error. A page without `base.html` would avoid
  that, but the issue asks for the site's layout.
- The 500 page shows the language that was active for the request, but cannot switch it.

## Decisions (mine, 2026-12-14)

My criteria: simple code, usable pages, Django built-ins first. The question was offered
with options, their cost and a recommendation.

D1. **The 500 page hides the menu and the language switcher and keeps the logo (B).** In
    Django's empty 500 context a logged-in user would see "Log in / Register", and the
    language form would fail with 403 without its CSRF token. Two empty blocks hide both.
    Rejected: A, `base.html` as it is (a misleading header, a broken button); C, our own
    `handler500` with the request (a full header, but it reads the user from the database,
    so when the database is down the error page fails too). Revisit when the 500 page
    needs something from the request.
