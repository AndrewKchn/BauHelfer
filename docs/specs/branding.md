# Spec: logo, icons and a landing page (#84)

Status: **agreed for iteration 1**, before any tests; **iteration 2 agreed** (D15–D18, Claude's defaults, accepted). I decided D1, D2, D4–D6 and D11 on
2026-12-14 and accepted Claude's recommendation D3 and defaults D7–D10. I decided D19–D21
on 2026-12-14. **Iteration 3 agreed** on 2026-12-14: D22 and D24 mine, D23 Claude's draft
that I accepted, D25 and D26 Claude's defaults, accepted. After the first screenshots
on 2026-12-14: D27 and D28 mine. **Iteration 4 agreed** on 2026-12-14: D29 and D30
Claude's defaults, accepted; D31 mine.
**#193 agreed** on 2026-12-14: D32–D35 mine, the sizes of D34 Claude's default, accepted.

## Goal

The site is easy to recognise, also for workers who read little German: a logo in the
browser tab and the header, one set of icons for buttons, the menu and the job types, and a
landing page for guests that says in one screen what BauHelfer is. Every image is a static
file of ours, served by WhiteNoise, with a licence that allows a public repo.

## Mockups

The mockups (`docs/mockups/`) show the header with the word "BauHelfer" only, no icons
anywhere, and no landing page: the home page is the job list (#18). Differences:

| Mockup | App | Decided in |
| --- | --- | --- |
| "BauHelfer" as text | the helmet logo, then "BauHelfer" | D9 |
| "☰" menu button | an SVG icon | D5 |
| no icons on job cards | the job type's icon | D5 |
| home page = job list | a landing page for guests; the list moves to `/jobs/` | D2, D3 |

## Decisions

### The whole ticket

D1. **The ticket keeps to its "Done when…"; the PWA step moves to #183** (mine,
    2026-12-14; option A). Logo and favicon, the icon set, a hero image, the page weight
    check and the licences in `README.md`. Rejected: B, the same plus a PWA manifest and
    PNG app icons (half a day more and a check on two phones, little of it seen by a
    visitor; moved to #183 as an idea:
    [comment](https://github.com/AndrewKchn/BauHelfer/issues/183#issuecomment-7686649573));
    C, only the logo (the home page stays without an image). Revisit when #183 is planned.
D2. **A landing page at `/` for guests, after the layout of profistudis.de** (mine,
    2026-12-14; option C; criterion: portfolio first, a recruiter opens the site as a
    guest). Four blocks, top to bottom: a hero (one photo, the headline, buttons "Find work"
    and "Post a job"), the 10 job types as links to the job list filtered by that type
    (`?job_type=…`, the filter of #18), "How it works" in 3 steps with icons, and a closing
    call to action with "Register". Only the layout is taken, not their texts or design.
    Not taken: photo cards per category (10 more photos), reviews (we have only test data,
    so they would look made up), blog, contact person, city links (we have one city).
    Rejected: A, a hero strip above the job list for guests only (Claude's recommendation:
    least code); B, the same strip for everyone (a worker scrolls past it every day).
    Revisit when the landing page needs a block the job list cannot give (e.g. real
    reviews).
    **Changed by D23**: the first button says "Find a job", not "Find work".
D3. **The job list moves to `/jobs/`; a logged-in user who opens `/` is redirected
    there** (Claude's recommendation, accepted). The landing page is for people who do not
    know the site yet; a user who logged in came for the jobs. `LOGIN_REDIRECT_URL` and the
    other redirects to `home` need no change: they reach the list through this redirect.
    Revisit when logged-in users need something of the landing page.
    **Changed by D24**: the job list keeps the URL name `home`, so these redirects reach
    `/jobs/` directly, without the redirect from `/`.
D4. **Icons from Tabler Icons (MIT), outline style** (mine, 2026-12-14, after a sheet that
    compared Lucide, Tabler and Heroicons for each place). Tabler has a fitting icon for 9
    of the 10 job types: a ladder for scaffolding, a trowel for plastering, a wall for
    bricklaying. Rejected: Lucide (Claude's first recommendation; ISC; three job types only
    with stand-ins), Heroicons (no shovel, ladder, wall or trowel), drawing our own (the
    most time, the weakest result). Revisit when an icon we need is missing in Tabler.
D5. **Icons in every place, not only on the landing page** (mine, 2026-12-14): the menu
    button, "Near me", "Log in", "Register", "Chats", the job type on job cards, the job
    types and the 3 steps of the landing page. About 20 icons; the same style everywhere.
    Rejected: the landing page and the job cards only (about 13 icons; the "☰" character
    looks different on every phone). Revisit when a page gets too busy.
D6. **Drywall helper gets `layers-subtract`** (mine, 2026-12-14): no set has a good
    drywall icon; sheets on top of each other come closest. Revisit when Tabler adds one.
D7. **Each icon is a copied SVG file in `templates/icons/`, put into the page with
    `{% include %}`** (Claude's default, accepted). Only the icons we use are copied, with
    Tabler's `LICENSE` next to them; they are downloaded files, never edited by hand
    (`CLAUDE.md`). Inline SVG costs no extra request, and its `stroke="currentColor"` takes
    the text colour, so it works in the light and the dark theme. One mapping "job type →
    icon" in Python, so templates do not repeat it. Revisit when the same icon is used so
    often that the page weight grows.
    **Changed by D15**: a template tag puts the file into the page instead of a bare
    `{% include %}`; the rest of D7 stays.

D11. **One colour rule for the whole site, checked by a test** (mine, 2026-12-14; option
    B; criterion: the rule must hold without anyone remembering it, as it did not in #26
    and #45). Counting the colours for this ticket found 12 in the light theme, 7 of them
    on status badges, plus one map colour outside the theme. The rule:
    1. Templates and our JavaScript use theme colours by name (`primary`, `error`, …),
       never `#hex` or Tailwind's palette (`bg-red-500`).
    2. Brand colours are not status colours: navy (`primary`) is for actions, orange
       (`accent`) for "free places" (Needs N workers, the progress bar, stars).
    3. One meaning per status colour: green (`success`) good for you, yellow (`warning`)
       waits for someone's decision, red (`error`) a refusal, an error or a dangerous
       action, blue (`info`) closed through no fault of yours, grey (`secondary`) finished
       or inactive.
    4. A new status takes one of these meanings; a new colour needs its own spec decision
       and the contrast test of #83.

    The test: no `#hex` and no Tailwind palette colours in `templates/` and
    `static/js/place_search.js`; the status tabs (`tab_groups` in `apps/jobs/views.py`) use
    only the five status classes. So in this ticket "Withdrawn" and "Past" go from beige
    (`bg-base-300`, a background colour, #26) to grey, and the "you are here" dot on the map
    (`#2563eb`, `job_map.html`) takes `info` from the theme, so it changes with it.
    The meanings of existing badges ("Removed" is yellow like "Pending", the red unread
    count, orange and yellow side by side) go to #48. Rejected: A, writing the rule down
    only; C, also fixing the meanings here (touches the screens of #20, #26, #45). Revisit
    when a status needs a meaning none of the five colours has.

### Iteration 1: logo and favicon

D8. **The logo is the A2 helmet of #96: an orange helmet on a navy rounded square, one
    file `static/img/logo.svg`, used as the favicon and in the header** (Claude's default, accepted).
    The square brings its own background, so the same file is readable on a light and a
    dark page (drawn in #96 for both). Revisit when the logo needs a version without the
    square.
    **Changed by D12**: the mark is now the hard hat with crossed sledgehammers; the rest of D8
    (one file, navy square, favicon and header) stays.
D9. **Header: the logo (28 px) and then the word "BauHelfer", together one link to the
    home page** (Claude's default, accepted). The logo's `alt` is empty, as the word next to it
    already names the link; screen readers read "BauHelfer" once. Revisit when the header
    has no room for both on a phone.
    **Changed by D34**: the logo is 40 px, 48 px from 640 px, in a bigger button.
D10. **Favicon as SVG only** (Claude's default, accepted): `<link rel="icon" type="image/svg+xml">`
    in `base.html`. A browser that has this link no longer asks for `/favicon.ico`, so the
    404 in the log is gone. Safari before 26 shows no SVG favicon; the PNG icons of #183
    would cover it. Revisit when the PWA step of #183 is built.
D12. **The mark is a hard hat with two crossed sledgehammers on the navy rounded square,
    traced from an image I generated with Gemini** (mine, 2026-12-14). A2 was only a
    helmet, and many sites use one; the hammers make it ours. I generated three images in
    Gemini (a worker with a shovel, a helmet with hammers on white, the same on navy) and
    chose the third: it reads best at 16 and 28 px and needs no background change between
    themes. potrace turns it into SVG paths (5 KB instead of a 337 KB JPEG), in the theme's
    navy, orange and white. I tried Gemini's own palette (navy #172B44, amber #F5A623, grey
    background #F4F6F8) on the whole site locally and went back to ours: I did not like how
    the site looked in them. The JPEGs are not in the repo. Revisit when the mark has to
    work in one colour (print, a stamp).
    **Changed by D32**: the mark is the hard hat alone; the sledgehammers are gone.
D13. **The word in the header in two theme colours: "Bau" in the text colour, "Helfer" in
    the accent** (mine, 2026-12-14), as in the Gemini images but with our colours, so no
    new colour (D11). One word for screen readers (`Bau<span>Helfer</span>`, no space).
    The light theme's orange on cream is below 4.5:1, which WCAG allows for a logotype.
    Revisit when the word is shown anywhere but next to the logo.
    **Changed by D35**: "Bau" above "Helfer", in two lines; the colours stay.
D14. **The login page shows the worker with a shovel above the form** (mine, 2026-12-14):
    the first Gemini image, traced, without its text and Russian tagline, as an inline SVG
    `templates/illustrations/worker.svg`. It is coloured by theme classes only (the text
    colour and the accent), so it follows the theme; the white parts are transparent, so in
    the dark theme it reads as a light outline. Decorative: `aria-hidden`, no translation.
    Revisit when the landing page of iteration 3 needs an image too.

## Tests (iteration 1)

- Integration: every page links the favicon `logo.svg`, and the static file exists.
- Integration: the header has the logo image with an empty `alt`, inside the home link.
- Integration (D13): in the header, "Helfer" is inside `text-accent`, "Bau" is not.
- Integration (D14): the login page has an inline SVG before the heading, `aria-hidden`,
  theme classes only (no hex).
- Unit: `logo.svg` is a valid SVG with a `viewBox` (it scales to any size).
- Unit (D11): no `#hex` or Tailwind palette colour in `templates/` and our JavaScript;
  `tab_groups` uses only `badge-success`, `badge-warning`, `badge-error`, `badge-info`,
  `badge-secondary`.

### Iteration 2: icons

D15. **A template tag `{% icon "name" class="…" %}` puts an icon into the page** (Claude's
    default, accepted). It reads `templates/icons/<name>.svg` and adds what the copied file lacks:
    `aria-hidden="true"` (the text next to it already says what the button does), the size
    class, and no fixed `width`/`height`, so the class sets the size. The file stays as
    Tabler made it. A bare `{% include %}` (D7) could not add these without a wrapper
    around every icon. A wrong name stops the page with an error in development and in
    the tests, never shows a blank. The tag lives in `apps/jobs/templatetags/icons.py`, as
    the job types are the jobs app's. Revisit when another app needs its own icons.
D16. **Job type → icon, one mapping in the same module** (Claude's default, accepted, after
    D4 and D6): demolition `hammer`, debris clearing `trash`, carrying materials `package`,
    earthworks `shovel`, site cleaning `brush`, scaffolding `ladder`, bricklayer's helper
    `wall`, drywall `layers-subtract`, plastering `trowel`, painting `paint`.
    `{% job_type_icon job.job_type class="…" %}` uses it. Revisit when a job type is added
    (a test fails until it has an icon).
D17. **Where icons go in this iteration** (Claude's default, accepted, from D5): the menu button
    (`menu-2` instead of "☰", its `aria-label` stays), "Log in" (`login`), "Register"
    (`user-plus`), "Near me" (`map-pin`), "Chats" in the menu (`message-circle`), and the
    job type on the job list card (before its name). Always left of the text, in the text's
    colour (`currentColor`), 16 px in small buttons and 20 px on the card. The landing page
    icons come with the landing page (iteration 3). The cards of "My jobs" and "My
    applications" keep text only. Revisit when one of them looks bare next to the job list.
    **Changed by D19**: every item of the menu gets an icon, not only "Chats".
    **Changed by D21**: the district gets `map-pin` on those cards too.
    **Changed by D27**: the icons of "Log in" and "Register" show only from 400 px.
D18. **Tabler Icons 3.58.0, from its npm package, checked against the package's sha512**
    (Claude's default, accepted, as Leaflet in #42): only the 15 icons we use and Tabler's `LICENSE`
    go to `templates/icons/`, listed in `CLAUDE.md` as downloaded files never edited by
    hand. Revisit when Tabler is updated: the same download over the old files.
D19. **Every item of the menu starts with an icon** (mine, 2026-12-14; option A, after the
    screenshot of D17 where "Chats" alone had one and the rows looked uneven): "My
    profile" `user`, "My applications" `clipboard-list`, "My company" `building`, "Post a
    job" `square-plus`, "My jobs" `briefcase`, "Chats" `message-circle`, "Log out"
    `logout`; 21 icons in all. A worker who reads little German finds an item by its
    icon (the Goal). Rejected: B, no icon in the menu at all (one line less, but against
    D5). Revisit when the menu gets an item no icon fits.
D20. **The "No photo" placeholder shows our logo's mark** (mine, 2026-12-14; option B):
    the hard hat with crossed sledgehammers of `logo.svg` (D12), in one colour, pale in the
    text's colour (`fill-current`), with "No photo" under it as before. Only the outline
    layer of the logo is used: alone it is the whole mark. It replaces the hard hat drawn in
    #64 (job-photos.md D26), so the placeholder matches the brand. Rejected: A, the job
    type's icon (says what the job is, but the card shows that icon twice); C, keep the
    hand-drawn hard hat (drawn in another style than the logo and Tabler). Revisit when a
    job without photos needs to say more than "no photo".
    **Changed by D33**: the mark there is the hard hat alone too.
D21. **The district starts with the `map-pin` icon** (mine, 2026-12-14): wherever a job's
    district is shown (the job list card, the job page, the job summary of "My jobs", "My
    applications", the cancel and review pages), the same icon as "Near me", 16 px, in the
    text's colour. One icon for "place" on every page. Revisit when an address is shown
    next to the district on a public page.

## Tests (iteration 2)

- Unit (D16): every job type has an icon, and its file is in `templates/icons/`.
- Unit (D18): every icon file is Tabler's (its `icon-tabler-<name>` class), and
  `templates/icons/LICENSE` is Tabler's MIT licence.
- Unit (D15): the tag's output has `aria-hidden="true"`, the given class, no `width` or
  `height`, and `stroke="currentColor"`; a name without a file raises an error.
- Integration (D17): the menu button shows `menu-2` and no "☰"; a guest sees the "Log in"
  and "Register" icons; "Near me" and "Chats" have theirs; a job card shows its job type's
  icon.
- Unit (D20): the placeholder has the logo's mark (`aria-hidden`, `fill-current`), "No
  photo", and no hand-drawn hard hat.
- Integration (D21): the district on the job list card, the job page and "My jobs" starts
  with the `map-pin` icon.

### Iteration 3: the landing page

D22. **The hero photo is an image I generated with Gemini, saved as one WebP of 1024 px,
    quality 70 (about 107 KB): `static/img/hero.webp`** (mine, 2026-12-14; option A). A
    building site in Munich in morning light: two cranes, scaffolding, brick houses, and a
    worker in an orange hard hat seen from behind, carrying a board. No face (GDPR), no
    text in the image, and the hard hat has the orange of the logo. 1024 px at quality 70
    stays sharp on a phone and a laptop at half the limit of 200 KB; 1344 px at quality 80
    was 223 KB. The JPEG from Gemini is not in the repo (as in D12). In the page it is an
    `<img>` with `alt=""` (decorative: the headline says what the page is) and
    `fetchpriority="high"` (it is the first thing seen), cut to fill the hero
    (`object-cover`) around the worker, under a dark layer of the theme's `neutral`
    colour so the white text is readable (D11: no colour outside the theme). On a phone
    the hero is about 70 % of the screen high, so the next block shows below it.
    Rejected: B, a free stock photo (the same photo may be on other sites); C, the
    worker drawing of D14 (no photo, against "Done when…", and the page would look like
    the login page). Revisit when the photo has to show something the site does not do.
D23. **The texts of the landing page** (Claude's draft, accepted by me, 2026-12-14). The
    hero: "Construction jobs in Munich", "Short jobs on building sites. Apply in a minute,
    in your language.", the buttons "Find a job" (to the job list) and "Post a job" (to
    registration, as the guest's "Post a job" link in the job filters). "Find a job" and
    not "Find work" (D2): the site already has "Find a job" for the same action (the empty
    "My applications" page), and it is translated. The job types: "Jobs by type". "How
    it works", from a worker's side, as most users are workers: 1 `search` "Find a job":
    "Filter by job type, district and date, or open the map."; 2 `send` "Apply": "Say how
    many workers you bring. The job is shown in your language."; 3 `circle-check` "Get
    accepted": "Agree on the details in the chat and leave a review after the job." The
    close: "Ready to start?", "Registration is free. Then choose: you look for work or for
    workers.", the button "Register". The tab title: "Construction jobs in Munich ·
    BauHelfer". Every text says only what the site does: an account has one role, chosen
    in onboarding (#10), so Claude's first draft "Workers and employers use the same
    account" was wrong and was replaced. New strings are translated into the 6 languages
    as in `CLAUDE.md`. Revisit when the site does something the texts should mention.
    **Changed by D28**: a block about translation, and step 2 says only "Say how many
    workers you bring."
D24. **The job list keeps the URL name `home` and moves to `/jobs/`; the landing page is
    `landing` at `/`** (mine, 2026-12-14; option A). One line of `config/urls.py` changes,
    and every link to the job list (14 in the code, about 30 test files) goes to `/jobs/`
    unchanged; the old tests stay as they are, so green old tests show that the move broke
    nothing. After login and logout (`LOGIN_REDIRECT_URL`, `LOGOUT_REDIRECT_URL`) the user
    goes straight to `/jobs/`. The name no longer says "home page": a comment next to it
    says why. Rejected: B, rename the list to `job_list` and give `home` to the landing page
    (honest names, but about 45 files change, and a link missed in the job filters would
    send a guest to the landing page). Revisit when the URL names are cleaned up for
    another reason.
    **Correction** (2026-12-14, found when the code ran): "the old tests stay as they are"
    was wrong. 8 old tests in 5 files wrote the path `"/"` as a string, or found the header
    logo by the name `home`; only their paths changed (`/jobs/`, `reverse("home")`, the
    logo `reverse("landing")`), what they check stayed the same.
D25. **Smaller choices of the landing page** (Claude's defaults, accepted): the logo in
    the header links to `landing` (`/`), so a guest gets the landing page and a logged-in
    user the job list through D3's redirect; the page extends `base.html` (the header and
    the menu as everywhere); the 10 job types are links to `/jobs/?job_type=<type>`, each
    with its icon of D16, two columns on a phone; "Post a job" for an employer stays in
    the menu and on "My jobs". Revisit when the landing page needs its own header.
D26. **The redirect of a logged-in user from `/` is a 302** (Claude's default, accepted): a
    temporary redirect, as it depends on who asks; a browser does not remember it, so after
    logout `/` shows the landing page again. Revisit when `/` shows logged-in users
    something.
D27. **The icons of "Log in" and "Register" in the header show only from 400 px** (mine,
    2026-12-14; option A). The screenshots of the landing page showed that the D17 icons
    make the guest's header wider than a 360 px phone in German (5 px) and Romanian
    (19 px), on every page, so the page slides sideways. Below 400 px the two buttons are
    text only, as before D17; the text is what a worker needs. Rejected: B, icons without
    text on a narrow screen (a worker who reads little German may not know the "log in"
    icon); C, no icons in the header at all (loses them on every screen, against D5).
    Revisit when the header gets another button.
D28. **A block "Speak your language" between "Jobs by type" and "How it works"** (mine,
    2026-12-14; option A, after I noticed the page said almost nothing about translation
    and nothing about the chat in different languages). Tabler's `language` icon, the
    title "Speak your language" and "Write in your language: BauHelfer translates the job
    and the chat for the other side. The original is always one tap away." It says only
    what the site does: the job (`apps/jobs/shown_text.py`) and the chat messages
    (`apps/chat/shown_text.py`) are translated into the reader's language, both with
    "Show original"; reviews are not, so they are not named. Step 2 of D23 loses "The job
    is shown in your language." (now a repeat). Rejected: B, only a sentence in step 3
    (the main feature in small print); C, a sentence in the hero (the first screen is
    already full, and longer in German). Revisit when another kind of text is translated
    or stops being translated.

## Tests (iteration 3)

- Integration (D24, D26): a guest gets the landing page at `/`; a worker and an employer
  get a 302 to `/jobs/`; `/jobs/` is the job list for a guest and for a worker;
  `reverse("home")` is `/jobs/`.
- Integration (D22): the landing page has the hero `<img>` of `hero.webp` with `alt=""` and
  `fetchpriority="high"`; unit: `static/img/hero.webp` is a WebP, 1024 px wide, at most
  200 KB.
- Integration (D23): "Find a job" links to `/jobs/`, "Post a job" and "Register" to
  registration; the three steps with their icons; the tab title.
- Integration (D25): ten links to `/jobs/?job_type=<type>`, one per job type, each with its
  icon; the header logo links to `/`.
- Integration (D28): the block "Speak your language" with the `language` icon, before
  "How it works".
- Integration (D27): the "Log in" and "Register" icons in the header carry the class that
  hides them below 400 px.
- The existing translation test: every new string is translated into the 6 languages.

### Iteration 4: page weight and licences

D29. **The page weight is checked once and guarded by one test: no file in `static/img/`
    is over 200 KB** (Claude's default, accepted). Measured on 2026-12-14 at 360 px, first
    visit, as Render serves it (WhiteNoise compresses CSS, JS and HTML; the CSS is built
    with `--minify`):

| | `/` (landing) | `/jobs/` | `/accounts/login/` |
| --- | --- | --- | --- |
| HTML (gzip) | 3.6 KB | 7.9 KB | 4.1 KB (with the worker drawing) |
| CSS (minified, gzip) | 18 KB | 18 KB | 18 KB |
| htmx (gzip) | 16.6 KB | 16.6 KB | 16.6 KB |
| `logo.svg` | about 2 KB | about 2 KB | about 2 KB |
| `hero.webp` | 108 KB | — | — |
| **Total** | **about 148 KB** | **about 45 KB** and the job photos | **about 41 KB** |

The only image on every page is the logo (5 KB before compression); the hero loads on
the landing page only; the icons are inline SVG in the HTML, not files; job photos
are made smaller on upload (#64). No budget per page: nothing could break it today.
Revisit when a page gets a second photo, or the CSS grows past 30 KB compressed.

D30. **`README.md` gets a section "Images and icons" after "Stack": every image file, its
    source and its licence** (Claude's default, accepted). The logo and its mark
    (`static/img/logo.svg`, `templates/illustrations/logo-mark.svg`), the worker
    (`templates/illustrations/worker.svg`) and the hero (`static/img/hero.webp`): my own
    images generated with Google Gemini, traced with potrace or converted to WebP, made for
    this project, no real person in them. Tabler Icons 3.58.0 (`templates/icons/`): MIT,
    `templates/icons/LICENSE`. Leaflet 1.9.4 map markers (`static/leaflet/images/`):
    BSD-2-Clause, `static/leaflet/LICENSE`. The section states facts only (who made an
    image, with what) and no legal claim about AI images; the repo has no `LICENSE`, so it
    grants no reuse. daisyUI and htmx are not images and stay in "Stack". The row about
    the "No photo" placeholder (now the logo's mark, D20) in `docs/mockups/README.md` is not
    edited here: that file changes in Docs sync, so it goes to #100 as a comment.
    Revisit when an image from someone else is added.
    **Changed by D31**: two lines instead of a table.
D31. **The README section is two lines, not a table of files** (mine, 2026-12-14; option
    A, after I saw the table in `README.md`: too long next to its other sections). Who
    made our images, and the two licences of others (Tabler MIT, Leaflet BSD-2-Clause),
    each `LICENSE` next to its files; the file paths stay in D30. Rejected: B, a separate
    `docs/CREDITS.md` with a link from the README (one more document to keep up, and the
    "Done when…" item names `README.md`); C, the table of D30. Revisit when an image from
    someone else is added.

## Tests (iteration 4)

- Unit (D29): every file in `static/img/` is at most 200 KB.
- No test for the README section (D30): it is text; I read it in the PR.

### #193: the hard hat alone

D32. **The mark is the hard hat alone, scaled up to fill the navy square** (mine,
    2026-12-14). At 16–40 px the white sledgehammers of D12 merge with the orange hard hat
    into one spot: on a laptop it was not clear that it is a hard hat. The hard hat path of
    D12 is kept as it is (the same tracing), only the four sledgehammer pieces and the
    white layer are removed, and it is scaled to about 75% of the square's width, centred.
    D12 chose the hammers to stand apart from other helmet logos; the word "BauHelfer" next
    to the mark (D9, D13) does that now. I tried locally first: the hard hat alone in the
    browser tab and the header only, then a bigger header with the old mark (D34), and
    chose the hard hat alone everywhere. Rejected: keep the sledgehammers and only make the
    header bigger (tried with a 56 px logo: still hard to tell on a laptop); the hard hat alone in
    the tab only (two marks on one site). Revisit when the mark has to stand without the
    word (an app icon, a social preview).
D33. **The "No photo" placeholder shows the hard hat alone as well** (mine, 2026-12-14):
    `logo-mark.svg` keeps only the hard hat piece of the outline, and its viewBox is cut to
    it, so the hard hat fills the same 36 px. One mark on the whole site (D20). Revisit
    with D20.
D34. **The header's home button is bigger: `btn-lg` with a 40 px logo on a phone,
    `btn-xl` with a 48 px logo from 640 px (`sm:`); the word stays `text-xl` (20 px) on a
    phone and is `text-2xl` (24 px) from 640 px** (mine, 2026-12-14: a bigger button, logo
    and word; the sizes Claude's default, accepted). The logo is 8 px lower than its button,
    so it does not touch the edges (at 56 px it did). At 360 px a logged-in user's header
    did not fit: the logo went 3 px past the left edge and the word ran into "EN". So the
    block with the logo keeps its full width (`min-w-fit`) and the email next to the menu
    is cut shorter instead (`andrii…` instead of `andrii@e…`, mine, 2026-12-14): who is
    logged in is in the menu too. Rejected: a 36 px logo on a phone to keep more of the
    email. Revisit when the header gets one more item at 360 px.
    **Changed by D35**: the word is in two lines, 18 px on a phone and 24 px from 640 px;
    with it the German guest header fits 360 px, and the email is cut less.
D35. **The word is in two lines, "Bau" above "Helfer", on every width, without a hyphen**
    (mine, 2026-12-14): 18 px each on a phone (`text-lg`, `leading-none`), 24 px from
    640 px, so on a laptop the two lines are as high as the 48 px logo. With the 40 px logo
    of D34 and the word in one line, the German guest header ("Anmelden", "Registrieren")
    was 12 px wider than 360 px in the E2E test, which keeps 15 px for the scroll bar.
    The two lines need less width and leave room for the other languages. No hyphen: the
    two lines are the logo's shape, not a word broken at the line's end; I compared both
    on screenshots. A screen reader may read "Bau" and "Helfer" with a pause (two blocks);
    the name stays readable. Rejected: the logo back at 28 px on a phone (too small); only
    the logo on a phone, the word for screen readers only (the name is not seen); "BH" on a
    phone (in German the short form of "Büstenhalter"); "Anmelden" as an icon only (changes
    D27, worse for a worker who reads little German); smaller guest buttons (harder to tap);
    letting the E2E test take a phone's overlay scroll bar (`is_mobile`: only 3 px left).
    Revisit when the header gets one more item at 360 px.

## Tests (#193)

- Unit (D32): `logo.svg` has one path with one outer contour (one absolute `M`): the hard
  hat, no sledgehammers.
- Unit (D33): the placeholder's path has one outer contour too, and is still the logo's
  path (the test of D20).
- No test for the sizes of D34 and D35: they are looks; I check them on the 360 px
  screenshot and on a laptop. The E2E test "every page fits a phone in German" (#40)
  already fails when the header is too wide at 360 px.
