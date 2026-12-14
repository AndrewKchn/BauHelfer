# Spec: own error pages: 404, 500, 403, 400 (#132)

Status: **agreed**. I decided the questions on 2026-12-14, before any tests. Iteration 1:
404 and 500 (R1–R6, D1); iteration 2: 403, the CSRF failure page and 400 (R7–R11, D2, D3).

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

### Iteration 2: 403, CSRF failure and 400 pages (D2)

R7. `templates/403.html` extends `base.html`: a heading, one line that the page is meant for
    the other kind of account (worker or employer), the link to the job list. Django's
    `permission_denied` shows it, e.g. when `RoleRequiredMixin` refuses a worker an
    employer's page. It renders with the request, so the header is the usual one.
R8. `templates/403_csrf.html` extends `base.html`: a heading, one line that the form is out
    of date and should be opened and sent again, the link to the job list. Django's
    `csrf_failure` shows it instead of its technical English page; in our Django 5.2 it
    renders with the request too, so the header is the usual one.
R9. `templates/400.html` extends `base.html`: a heading, one line that the request could
    not be processed, e.g. because it had too many files, and the page should be opened
    again (D3), the link to the job list. Django's
    `bad_request` shows it for a `SuspiciousOperation` (e.g. a foreign `Host`, more than
    1000 form fields); in our Django 5.2 it renders with the request, so the header is the
    usual one.
R10. R5 and R6 hold for all three pages. With them every exception Django turns into an
     error answer (`Http404`, `PermissionDenied`, `SuspiciousOperation`, any other) shows
     our page.
R11. Our context processors (`unread_messages`, `open_appeals`) work for a request without
     `request.user`: they return 0, as Django's own `auth` processor gives an anonymous
     user (D3).

## Out of scope

- 403 and 400 were out of scope here first; changed by D2.
- 405 for a GET on a POST-only URL (`/jobs/<id>/apply/` after a form error, then the
  phone reloads the tab): Django answers with an empty page and has no template for it;
  fixing it needs code in each view. An idea for the Docs sync — M8 issue.
- An error answer to an HTMX request (chat, translation button, place search): HTMX does
  not swap it in, so nothing changes on the screen and our page is not shown. An idea for
  the Docs sync — M8 issue.
- 502 / 503 / 504 from Render (waking up, a deploy, gunicorn's 30 s timeout): the request
  does not reach Django, or Django does not answer in time; Render shows its own page.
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
AC7. A logged-in worker who opens an employer's page (My jobs) gets 403 with our page: its
     heading, a link to the job list and the usual header (the menu is there).
AC8. A form sent without a valid CSRF token (the login form, with CSRF checks on in the test
     client) answers 403 with our CSRF page: its heading and a link to the job list.
AC9. A request with a foreign `Host` header answers 400 with our page: its heading and a
     link to the job list.
AC10. The three new templates start with `extends "base.html"` (the existing check, as
      AC5).
AC11. Unit: `unread_messages` and `open_appeals` return 0 for a request without `user`.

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
D2. **Own 403, CSRF failure and 400 pages too (C + 400), added during the ticket.** A
    worker who opens an employer's link gets Django's bare "403 Forbidden", and an outdated
    form gets Django's technical English CSRF page: the scariest error page for a worker
    on a phone. 400 costs the same (one template, rendered with the request) and closes
    the set: all four error handlers Django has show our pages. Rejected: A, leave
    Django's pages (no header, no way back); B, `403.html` only (the CSRF page stays
    technical). 405 and errors in HTMX requests stay out: they need code, not templates
    (Out of scope). Revisit when a 403 can have another cause than the role or the CSRF
    token, and the text no longer fits.
D3. **The context processors check for `request.user` (A), found by the 400 test.** A
    foreign `Host` stops the request in `CommonMiddleware`, before
    `AuthenticationMiddleware` sets `request.user`; `bad_request` still renders `400.html`
    with the request, so both our processors raised `AttributeError` and the 400 page
    became a 500 with a traceback in the log for every such bot request. Django's own
    `auth` processor already checks with `hasattr`. The one case an ordinary user can hit
    is more than 100 files in one form (`TooManyFilesSent`, e.g. photos picked from the
    gallery), so the 400 text names that instead of "your browser sent a request we could
    not read". Rejected: B, empty header blocks as on the 500 page (the processors run
    anyway); C, no 400 page (Django's bare text, the bug stays asleep). Revisit when a new
    context processor is added: it needs the same check.
