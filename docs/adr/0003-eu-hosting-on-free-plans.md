# ADR-0003: Hosting and services in the EU, on free plans only

**Status:** Accepted (planning, 2026-09; email in #27, photos in #64)

## Context
The site stores personal data of people in Germany (names, phones, chat messages), so the GDPR
applies. It is a learning project: no money, and no payment card given to any service.

## Decision
Every service runs in the EU on a free plan without a payment card: Render (Frankfurt) for the
app, Supabase (Frankfurt) for PostgreSQL and the job photos, Brevo (France) for email. A service
that needs a card even for its free tier is rejected. The one exception is the Claude API, which
has no EU region (see `docs/SECURITY.md` → Translation).

## Consequences
- 0 € for the whole project, also for the defense.
- Render sleeps after 15 minutes: the first visit then takes up to a minute.
- No worker process and no scheduled tasks (ADR-0006); no SMTP, Render's free plan blocks its
  ports, so email goes through Brevo's HTTP API.
- Supabase pauses a database after 7 days without activity.

## Applied in
- [PLAN.md → Stack](../PLAN.md#stack): Database, Hosting, Email rows
- [job-photos.md D2](../specs/job-photos.md#decisions): Supabase Storage, not Cloudflare R2 (needs a card)
- [notifications.md D1](../specs/notifications.md#decisions): Brevo's HTTP API through `django-anymail`
- [ai-translation.md D1](../specs/ai-translation.md#decisions): Claude, DeepL and Gemini compared
