# Spec: logo, icons and a landing page (#84)

Status: **agreed for iteration 1**, before any tests; **iteration 2 agreed** (D15–D18, Claude's defaults, accepted). I decided D1, D2, D4–D6 and D11 on
2026-12-14 and accepted Claude's recommendation D3 and defaults D7–D10.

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
D3. **The job list moves to `/jobs/`; a logged-in user who opens `/` is redirected
    there** (Claude's recommendation, accepted). The landing page is for people who do not
    know the site yet; a user who logged in came for the jobs. `LOGIN_REDIRECT_URL` and the
    other redirects to `home` need no change: they reach the list through this redirect.
    Revisit when logged-in users need something of the landing page.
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
D13. **The word in the header in two theme colours: "Bau" in the text colour, "Helfer" in
    the accent** (mine, 2026-12-14), as in the Gemini images but with our colours, so no
    new colour (D11). One word for screen readers (`Bau<span>Helfer</span>`, no space).
    The light theme's orange on cream is below 4.5:1, which WCAG allows for a logotype.
    Revisit when the word is shown anywhere but next to the logo.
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
