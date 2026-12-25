# Architecture

How BauHelfer is put together: where it runs, which services it talks to, how the apps work
together, the layers inside an app, the path of one request through Django, and the data model.
Why it was built this way: [docs/adr/](adr/README.md). The diagrams are Mermaid, so GitHub
draws them and they are edited as text.

## Where it runs

```mermaid
flowchart LR
    phone["Phone browser<br/>(worker or employer)"]

    subgraph render["Render · Frankfurt · free plan"]
        gunicorn["gunicorn · 1 worker"] --> django["Django app<br/>+ WhiteNoise (CSS, JS, Leaflet)<br/>+ rate limit counters in memory"]
    end

    subgraph supabase["Supabase · Frankfurt · free plan"]
        db[("PostgreSQL")]
        storage[("Storage<br/>job photos")]
    end

    brevo["Brevo · France<br/>email HTTP API"]
    claude["Claude API · USA<br/>claude-haiku-5-5"]
    osm["OpenStreetMap<br/>map tiles"]

    phone -- "HTTPS: pages, forms,<br/>HTMX requests" --> gunicorn
    phone -- "photo URLs<br/>(public bucket)" --> storage
    phone -. "map tiles<br/>(pages with a map only)" .-> osm
    django -- "Session pooler" --> db
    django -- "upload, delete<br/>(S3 API)" --> storage
    django -- "notification and<br/>confirmation emails" --> brevo
    django -- "texts to translate<br/>(once per language)" --> claude
```

Everything that stores data is in the EU ([ADR-0003](adr/0003-eu-hosting-on-free-plans.md));
the Claude API has no EU region, see [SECURITY.md](SECURITY.md) → Translation. There is no
worker process and no scheduled task: emails and translations happen inside the request
([ADR-0006](adr/0006-no-background-jobs.md)). gunicorn runs one worker, because the rate limit
counters of #91 live in its memory ([ADR-0009](adr/0009-one-gunicorn-worker.md)). The map
tiles come straight from OpenStreetMap; no address is sent anywhere, a job's point is the centre
of its place.

**Locally** none of the outside services is used: PostgreSQL runs in Docker, photos are saved
on disk under `media/`, emails are printed to the console, and a fake translator returns
`[en] …` instead of calling Claude. No account or key is needed.

## How the apps work together

Each Django app is one box, and one folder in `apps/` (`apps/jobs/`, …); the arrows from the
entry are the URL prefixes in `config/urls.py`. The home page `/` is the job list, so `jobs`
has two. `translations` has no URL: only `jobs` and `chat` call it. The browser loads photos straight from Storage, not
through Django.

```mermaid
---
config:
  layout: elk
---
flowchart LR
    browser(["Browser + HTMX"]) -->|"GET/POST"| entry["Django: request entry<br/>middleware + config/urls.py"]
    browser -.->|"photos by public URL"| storage

    subgraph apps["Django apps"]
        admin["Django admin"]
        reviews["reviews<br/>ratings after a done job"]
        accounts["accounts<br/>login, role, profiles"]
        jobs["jobs<br/>jobs, applications"]
        chat["chat<br/>messages"]
        translations["translations<br/>translation + cache, no URL"]
    end

    subgraph supabase["Supabase · Frankfurt"]
        db[("PostgreSQL")]
        storage(["Storage - job photos"])
    end

    entry -->|"/admin/"| admin
    entry -->|"/applications/"| reviews
    entry -->|"/accounts/"| accounts
    entry -->|"/ and /jobs/"| jobs
    entry -->|"/chat/"| chat

    jobs -->|"translate"| translations
    chat -->|"translate"| translations

    accounts -->|"emails"| brevo(["Brevo"])
    jobs -->|"emails"| brevo
    jobs -->|"photos"| storage
    translations -->|"cache miss"| claude(["Claude API"])

    apps -->|"every app"| db
```

## Inside an app

Every app has the same layers. Signing up (`/accounts/register/`, `RegisterView`) as an
example: middleware runs first for every request, `urls.py` picks the view, the view checks the
input with a form, saves through the model and hands the result to a template.

```mermaid
flowchart LR
    browser(["Browser"]) -->|"GET/POST /accounts/register/"| mw["Middleware<br/>sessions, auth, CSRF,<br/>OnboardingMiddleware"]
    mw --> urls["urls.py<br/>URL → view"]
    urls --> view["views.py<br/>logic, permissions"]
    view <-->|"validate input"| forms["forms.py"]
    view <-->|"read / save"| models["models.py"]
    models <--> db[("PostgreSQL")]
    view -->|"context"| tpl["templates/<br/>HTML"]
    tpl -->|"response"| browser
```

## One request through Django

A worker opens a job page. Every page goes the same way; the chat's polling
([ADR-0002](adr/0002-chat-by-polling.md)) and "Show original" are the same path with an HTMX
header, and HTMX swaps one block of the returned page
([ADR-0001](adr/0001-django-templates-and-htmx.md)).

```mermaid
sequenceDiagram
    participant B as Browser
    participant M as Middleware
    participant U as config/urls.py
    participant V as apps.jobs.views.JobDetailView
    participant DB as Models / PostgreSQL
    participant S as apps/jobs/shown_text.py
    participant T as translations
    participant TPL as Template

    B->>M: GET /jobs/42/
    Note over M: session, language (cookie or browser,<br/>a logged-in user's profile wins), CSRF,<br/>user (guests too), onboarding: a user<br/>without a role is sent to choose one
    M->>U: request
    U->>V: path "jobs/42/" → pk = 42
    V->>DB: Job + photos + the user's application
    Note over V,DB: time-based states are properties,<br/>computed now (Job.accepts_applications)
    V->>S: description_for(): who sees which text
    S->>T: translate(): description in the reader's language
    T->>DB: Translation by SHA-256 + language
    alt not cached
        T->>T: ask Claude (fake locally), save
    end
    V->>TPL: context
    TPL-->>B: HTML (base.html + job_detail.html)
```

### Which app owns what

The app's label (first column) is also the start of its table names, e.g. `jobs_job`; the
folder moved to `apps/` in #172, the label did not.

| App | Owns |
|---|---|
| `accounts` | User (email login, role, language), worker and employer profiles, role choice, email confirmation, data export and account deletion (#44), blocking and appeals (#45), the login and email rate limit counters (#91, [ADR-0009](adr/0009-one-gunicorn-worker.md)), `seed_demo` |
| `jobs` | Jobs, photos, applications, accept / reject / cancel / done, contacts after acceptance, notification emails, `shown_text()` ([ADR-0005](adr/0005-one-rule-for-shown-text.md)), the places and the place search (#41), the map and the "Near me" / radius filter (#42), removing a job (#45) |
| `chat` | Messages between an employer and an accepted worker, the unread count on every page, the message limits (#91) |
| `reviews` | Reviews after a done job, ratings on profiles, hiding a review (#45) |
| `translations` | The Claude translator, its fake, the cache, the limits ([ADR-0004](adr/0004-claude-translation-with-hashed-cache.md)) |
| `config` | Settings (base, local, production), URLs, request logging |

## Data model

The main fields only; the full list with the reasons is in
[PLAN.md → Data model](PLAN.md#data-model-core).

```mermaid
erDiagram
    User ||--o| WorkerProfile : "role = worker"
    User ||--o| EmployerProfile : "role = employer"
    User ||--o{ Job : "posts (employer)"
    User ||--o{ Application : "applies (worker)"
    Job ||--o{ JobPhoto : "up to 5"
    Job ||--o{ Application : "receives"
    Application ||--o{ Message : "chat"
    User ||--o{ Message : "sends"
    Application ||--o{ Review : "one per side"
    User ||--o{ Review : "writes"
    User ||--o{ Appeal : "sends"
    Job |o--o{ Appeal : "removed job (none for a block)"

    User {
        string email UK "login"
        string name
        string phone "optional"
        string role "employer | worker"
        string preferred_language
        datetime email_verified_at
        datetime work_permit_confirmed_at
        datetime blocked_at "by a moderator"
        string blocked_reason
        text blocked_note "moderators only"
    }
    WorkerProfile {
        int team_size "1 = individual, more = crew"
        list skills
        list languages
        string legal_status
    }
    EmployerProfile {
        string company_name "optional"
        list trades
    }
    Job {
        string job_type
        text description "max 1000"
        string original_language
        string address "exact: owner and accepted workers"
        string place "district or town, no coordinates"
        date date
        time start_time
        int hours "1-10"
        int workers_needed
        decimal hourly_rate "at least minimum wage"
        string status "open | filled | done | cancelled | removed"
        datetime done_at
        string removed_reason
        datetime removed_at
    }
    JobPhoto {
        image image "max 1600 px, no EXIF"
        image thumbnail "300 x 300"
    }
    Application {
        string message "max 500"
        string original_language
        int workers_offered
        int workers_accepted
        string status "pending | accepted | rejected | closed | cancelled | withdrawn"
    }
    Message {
        string text "max 1000"
        string original_language
        datetime read_at
    }
    Review {
        int rating "1-5"
        list tags
        datetime removed_at "hidden by a moderator"
    }
    Appeal {
        text text "max 2000"
        datetime sent_at
        string decision "accepted | rejected"
        text answer "the user reads it"
        datetime decided_at
    }
    Translation {
        string source_hash "SHA-256, no source text"
        string target_language
        text text
    }
    SiteSettings {
        bool email_verification_required "one row"
    }
```

`Translation` and `SiteSettings` have no links: a translation is found by the hash of a text,
not by a foreign key, so it can serve a description, an application message and a chat message
alike. A crew is one worker account with `team_size` above 1.
