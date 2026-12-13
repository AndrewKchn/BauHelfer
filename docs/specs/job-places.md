# Spec: Job places (#41)

Status: **agreed**, all three iterations built. I decided the questions below
on 2026-12-10 and 2026-12-11, before the tests of each iteration.

## Goal

The job map (#42) needs a point for every job, and the "Near me" filter needs a distance.
A job gets the point of its **place**, not of its address: the centre of its Munich district,
or later (iteration 2) of its town around Munich. No address is sent to a geocoding service,
and the map cannot show where the building is: the address stays visible only to accepted
workers (contacts.md).

The ticket grows in three iterations, one section each:

1. Centres of the 25 districts: `Job.map_point`, latitude / longitude removed.
2. Towns around Munich: new places with centres, one "outside the city" entry in the filter.
3. Search by postcode or name in the job form.

## Mockups

| Mockup | Planned | Now | Decision |
|---|---|---|---|
| Post a job | the address is found on the map, the district is shown under it ("Found on the map · Schwabing-West") | the employer picks the place; iteration 3 lets them find it by postcode or name | D1, D4 |
| Map | markers spread at the jobs' addresses | every job of a place stands on the same point; how the map shows several jobs on one point is decided in #42 | D1 |
| Map | "Schwabing-West · 1,2 km" on the job card | the distance is to the place's centre, not the address (#42) | D1 |
| Post a job, Jobs list | a district | a location: a district or a town; the label says "Location" | D9 |

## Iteration 1: centres of the 25 districts

### Requirements

R1. New module `apps/jobs/places.py` with `CENTRES`: for each of the 25 Munich districts of
    `District`, its centre as `(latitude, longitude)`, 3 decimal places (about 100 m).
    "Munich area (outside the city)" has no centre (D5).
R2. The centres are the centroids (centres of area) of the districts' boundaries in
    OpenStreetMap (`admin_level=9` inside München), computed once on 2026-12-10 (D6). The
    module docstring names the source, the date and the "© OpenStreetMap contributors"
    attribution.
R3. `Job.map_point`: the job's centre from `CENTRES`, or `None` for "outside the city". It reads
    only the job's `district`: no database query, no network call.
R4. The fields `latitude` and `longitude` are removed from `Job` by a migration (D7).

### Out of scope

- Towns around Munich: iteration 2. Search by postcode or name: iteration 3.
- The map, the markers, "Near me" and the distance in km: #42.

### Acceptance criteria (→ unit tests)

AC1. Every `District` except "outside the city" has a centre in `CENTRES`; "outside the city"
     has none; `CENTRES` has no other keys.
AC2. Every centre lies inside Munich's bounding box (latitude 48.06–48.25, longitude
     11.36–11.73).
AC3. No two districts share a centre.
AC4. `job.map_point` of a job in Sendling is Sendling's centre; of a job outside the city it is
     `None`; it asks no database query.
AC5. `Job` has no `latitude` or `longitude` field; the migration is in the repo
     (`makemigrations --check` finds no changes, the existing project test).

Tests that change: `tests/unit/jobs/test_models.py` (two tests on latitude / longitude are
removed) and the docstring of the form test that lists the fields the form leaves out.

## Iteration 2: towns around Munich

### Requirements

R5. `District` is renamed `Place`, the field `Job.district` is renamed `Job.place` (D9). A
    migration renames the column; every job keeps its value. The filter reads `?place=`.
    This rename is its own commit and changes no behaviour.
R6. `Place` gets 44 towns (D10) between the 25 districts and "Munich area (outside the city)":
    the 29 municipalities of Landkreis München and 15 towns of the other Landkreise of the
    Munich region, in alphabetical order. A town's value is its name in lower case with
    umlauts and ß spelled out (`ottobrunn`, `graefelfing`, `unterschleissheim`), its label
    its name in OpenStreetMap, not translated (like the districts).
R7. `places.py`: `CENTRES` gets the 44 towns' centres, computed as in R2 from their
    OpenStreetMap boundaries (`admin_level=8`); `TOWNS` is the set of the 44 town values.
R8. The job form's location list has three groups: "Munich" (the 25 districts, official
    order), "Around Munich" (the 44 towns, alphabetical), and "Another place outside the
    city" last (D11).
R9. The job list filter offers the 25 districts and one entry "Outside the city", which
    shows the jobs in all towns and those "outside the city" (D12). A town as the filter
    value (`?place=ottobrunn`) is not in the list and is ignored, like any unknown value
    (job-list.md R16).
    Changed by #42 ([job-map.md D11](job-map.md#decisions)): a town filters to that town.
R10. The job card, the job page, the employer's jobs and the chat header show the town's name
    as they show a district now (`get_place_display`).
R11. The label "District" becomes "Location", "All districts" becomes "All locations"; the
    new strings are translated into all 7 languages.

### Out of scope

- Search by postcode or name: iteration 3. Until then the form has a plain list of 70 entries.
- `seed_demo` stays with jobs in city districts.

### Acceptance criteria

Unit tests:

AC6. `Place` lists the 25 districts in official order, then the 44 towns alphabetically, then
     "outside the city": 70 entries.
AC7. `TOWNS` is exactly the 44 towns; each has a centre inside the Munich region (latitude
     47.9–48.5, longitude 10.8–12.0); the districts' centres stay inside Munich (AC2); no two
     places share a centre (AC3).
AC8. A job in Ottobrunn passes `full_clean()`; its `map_point` is Ottobrunn's centre.
AC9. The filter form's location choices are "All locations", the 25 districts and "Outside
     the city"; filtering by "Outside the city" keeps the jobs in towns and "outside the
     city" and drops those in districts; `?place=ottobrunn` filters nothing.
AC10. The job form's location field has the three groups of R8.

Integration tests:

AC11. Posting a job in Ottobrunn through the form saves it with `place="ottobrunn"`; the job
      list shows "Ottobrunn" on its card.
AC12. The job list with `?place=outside_munich` shows a job in Ottobrunn and one "outside the
      city", not one in Sendling.

## Iteration 3: search by postcode or name

### Requirements

R12. `places.py`: `POSTCODES`, for each district and town its postcodes, from the postcode
     boundaries in OpenStreetMap (`boundary=postal_code`): a postcode belongs to a place
     when at least 10 % of its area lies in it, so a postcode can lead to two places
     (81369: Sendling and Sendling-Westpark). 75 Munich postcodes, 162 pairs in all.
     "Outside the city" has none.
R13. `find_places(query)` in `places.py`: the places whose name or postcodes contain the
     query, districts first (official order), then towns (alphabetical). Case is ignored,
     and ä/ö/ü/ß and ae/oe/ue/ss are folded the same way on both sides, so "Gräfelfing",
     "Graefelfing" and "grafelfing" find the same town (D4). A query of fewer than 2
     characters gives the 25 districts. "Outside the city" is never in the result.
R14. A view `place_search` (`/jobs/places/?q=…`, employers only, like the job form, D18)
     answers with the suggestions as an HTML fragment: one button per place, its name and
     its postcodes; then, always last, "Another place outside the city", so a place that is
     not in the list can still be chosen; "Nothing found" above it when nothing matched.
R15. The job form keeps the plain location list (R8), so it works without JavaScript. Next
     to it a search field "Postcode or name" asks `place_search` through HTMX while the
     employer types (`hx-trigger="input changed delay:200ms, focus"`) and shows the answer
     under it (D17). A few lines of script hide the plain list once the page has
     JavaScript, and on a tap on a suggestion write its value into the list and its name
     into the field. The form sends the same value as before; the server checks it as
     before.
R16. The suggestions are `<button type="button">`: Tab and Enter work without own keyboard
     code, and screen readers announce them; the suggestion area is `aria-live="polite"`.
R17. On the edit page the search field shows the job's place.
R18. New strings ("Postcode or name", "Nothing found") are translated into all 7 languages.

### Out of scope

- Local names such as "Westend" or "Neuperlach" (D4).
- Searching the job list filter: it has 26 entries.

### Acceptance criteria

Unit tests:

AC13. Every district and town has at least one postcode, each of 5 digits; "outside the city"
      has none; every postcode of a district starts with 80 or 81.
AC14. 81369 leads to both Sendling and Sendling-Westpark; 85521 to Ottobrunn (and Hohenbrunn,
      whose Riemerling shares it).
AC15. `find_places("8136")` gives Sendling and Sendling-Westpark; "Gräfelfing",
      "graefelfing" and "GRAFELFING" each give Gräfelfing; "x" gives the 25 districts in
      official order; "xyz" gives nothing; no result holds "outside the city".
AC16. `find_places("haching")` gives the towns whose name contains it, alphabetically:
      Oberhaching, Unterhaching.

Integration tests:

AC17. `place_search?q=8136` as an employer answers 200 with buttons for Sendling and
      Sendling-Westpark, then "Another place outside the city"; `q=xyz` shows "Nothing
      found" and that last button; a guest is sent to log in, a worker is refused.
AC18. The job form page has the search field with `hx-get` to `place_search` and still the
      plain location list; posting the form with a town still saves it (AC11).

The tap on a suggestion (the few lines of script) is checked in a browser by the M7 test
ticket #179 (D15).

## Decisions

D1. **The point of a job is the centre of its place, not of its address** (mine, 2026-12-10).
    The ticket was "geocode the address with Nominatim". I asked what the coordinates are for:
    only the map and "Near me" (#42). A Munich district is 2–34 km², usually 3–4 km across,
    so its centre is close enough to say "near" or "far". No external service, no address
    leaving the site, nothing that can fail while saving a job. Rejected: geocoding the
    address with Nominatim (personal data sent out, failures and timeouts, exact points that
    #42 would have to blur); a postcode field next to the district (a second field that can
    contradict the district). Revisit when workers ask "where exactly?" or the map looks too
    crowded at 25 points: the postcode points of iteration 3 could become map points.
    Changes [worker-profile.md D3](worker-profile.md#decisions) ("maps use the job's
    coordinates, not the district").
D2. **Towns around Munich are saved as the job's place** (mine, 2026-12-10; my
    recommendation was to save them as "outside the city" and use the town only for search).
    A worker sees "Ottobrunn" instead of "Munich area": 15 km and 40 km are not the same trip.
    Details in iteration 2. Revisit when the town list becomes too long for the filter.
D3. **Which towns: Landkreis München and the main towns of the neighbouring Landkreise**
    (mine, 2026-12-10). The main towns: the seat of each neighbouring Landkreis and every
    town over 20,000 inhabitants; the list with its source comes in iteration 2. Rejected:
    only Landkreis München (Dachau, Freising, Erding are missing); all ~180 municipalities of
    the Munich region (a data file nobody can check by hand). Anything else stays "outside the
    city". Revisit when jobs "outside the city" become common.
D4. **The employer finds the place by its name or a postcode** (mine, 2026-12-10, my idea of
    one search field for both). Many employers know the postcode, not the Stadtbezirk. The
    postcode only finds the place; the place is saved, not the postcode. Case and umlauts are
    ignored, suggestions start after 2 characters. Details in iteration 3. Rejected: saving
    the postcode with its own point (a new field, a migration, a bigger data file); local
    names such as "Westend" or "Neuperlach" as search words (the postcode already finds
    them). Revisit when employers type local names that find nothing.
D5. **"Outside the city" has no point** (mine, 2026-12-10). It is a whole region, it has no
    centre; such jobs are far anyway. They are in the job list, not on the map. Revisit
    with D3.
D6. **Centres computed once from OpenStreetMap boundaries, kept in the code** (Claude's
    default, accepted). The centroid of each boundary, checked to lie inside it; 3 decimal places,
    because a district centre is not more exact than 100 m. The script is not kept: the
    boundaries change rarely, and the docstring says how to compute them again. Rejected:
    asking a service at run time (a network call for 25 fixed points).
D7. **`latitude` and `longitude` are removed** (Claude's default, accepted). Nothing fills or reads
    them, and they are always empty, so no data is lost. Keeping them would invite storing an
    exact point later without a decision. Changes [job.md D3](job.md#decisions-mine-2026-10-10).
D8. **The centres live in the code, not in a database table** (mine, 2026-12-10). I asked
    whether this is hardcoding. Places change once in years and only with the code, like
    `District` and `MINIMUM_WAGE`; they sit in one named place and are checked by tests.
    Rejected: a `Place` table with a `ForeignKey` from `Job` (a schema and a data migration,
    changes in the filter, the form, the cards, the admin, `seed_demo` and many tests, and the
    "outside the city" label could no longer be translated by `gettext`). Revisit in iteration 2:
    with about 60 places and their postcodes, a data file read by the code may be easier to
    read than a Python dict.
D9. **`District` becomes `Place`, `district` becomes `place`** (mine, 2026-12-11). Ottobrunn is
    not a district: a name that lies trips every reader of the code. The rename is mechanical
    and checked by the existing tests. Rejected: adding the towns to `District` (the name
    would be wrong from then on); renaming only the class (two names for one thing). The UI
    says "Location" (Claude's default): "Place" is not how forms ask for it in English. Cost:
    an old link with `?district=` no longer filters.
D10. **The towns: the Munich region** (mine, 2026-12-11; how D3 is applied). The "neighbouring
    Landkreise" are the other 7 Landkreise of the Munich planning region (Dachau, Ebersberg,
    Erding, Freising, Fürstenfeldbruck, Landsberg am Lech, Starnberg). From each: its seat
    and every town over 20,000 inhabitants (Wikidata, 31 Dec 2025): Dachau, Karlsfeld,
    Ebersberg, Vaterstetten, Erding, Freising, Neufahrn bei Freising, Moosburg, Germering,
    Fürstenfeldbruck, Olching, Puchheim, Landsberg am Lech, Starnberg, Gauting. From
    Landkreis München all 29 municipalities, without its three uninhabited forest areas.
    Rejected: the Landkreise bordering Landkreis München (Rosenheim, Miesbach,
    Bad Tölz-Wolfratshausen are not in the region). Revisit with D3.
D11. **The form's list has groups "Munich" and "Around Munich"** (Claude's default). 70 entries
    in one list are hard to scan until the search of iteration 3; HTML `<optgroup>` gives two
    headings at no cost. Changed on 2026-12-11 (mine, after the screenshots): in the form,
    "outside the city" is labelled "Another place outside the city"; "Munich area (outside
    the city)" read like the group "Around Munich", most visibly in Polish. The job card
    keeps "Munich area (outside the city)".
D12. **The filter folds the towns into one "Outside the city" entry** (mine, 2026-12-10; as
    discussed). 44 more filter entries would bury the districts; a worker who filters for
    "outside" wants everything outside. Revisit when workers ask for one town.
    Changed by #42 ([job-map.md D11](job-map.md#decisions)): the filter lists every town
    too; "Outside the city" keeps this meaning.
D13. **The data stays a Python dict** (Claude's default; the revisit of D8). One line per place
    is still easy to read at 69 places; a data file would need a loader and its own errors.
    Revisit in iteration 3 if the postcodes make it hard to read.
D14. **One search field instead of the list** (mine, 2026-12-11). Asked how the results
     should look, I chose one field with suggestions, as on classified-ads sites. Rejected:
     a search field with result buttons above the visible list (A: two controls);
     rebuilding the list's options (C: type, then open the list: two steps). Hiding options
     inside a `<select>` does not work on an iPhone, so the list cannot simply be filtered.
     How it is built: D17.
D15. **The search field's E2E test goes to a new M7 test ticket, #179** (mine, 2026-12-11; my
     recommendation was one E2E test in this ticket). `CLAUDE.md` keeps E2E tests in a
     milestone's test ticket, and M7 had none, so I added it, as for M2–M6. Costs: until
     #179, nothing runs the tap on a suggestion automatically; this ticket checks it by
     hand on screenshots.
D16. **Replaced by D17** (Claude's default, 2026-12-11): folding in Python for the options
     and in JavaScript for the query. With the search on the server, there is no folding in
     JavaScript.
D17. **The search runs on the server, through HTMX** (mine, 2026-12-11). I found ~100 lines
     of JavaScript too much for one field. HTMX is already in the project (ADR-0001), the
     search is Python in one place, and the Django test client tests it. Rejected: a full
     combobox in JavaScript (~100 lines, folding in two languages, only E2E can test it);
     suggestions as buttons built in JavaScript (~50 lines). Costs: a request to the server
     per pause in typing; a new view and URL. Revisit when the search must work offline.
D18. **`place_search` is for employers only** (Claude's default): only the job form uses it.
     It has the form's role check, not its profile check: that one redirects with a
     message, which makes no sense for a fragment HTMX puts under a field, and an employer
     without a profile never reaches the form. Its data are public; the check only keeps
     the URL from being one more open endpoint.
     Changed by #42 ([job-map.md D15](job-map.md#decisions)): it answers everyone.
D19. **A postcode leads to every place it lies in** (mine, 2026-12-11). 34 of about 160
     postcodes cross a border (81369: Sendling-Westpark 69 %, Sendling 28 %; 80689: Laim,
     Hadern, Pasing). I asked whether one postcode could give one place. Rejected: giving
     each postcode only to the place with most of its area: an employer in the Hadern part
     of 80689 would see only Laim, choose it, and the job would stand in the wrong district
     without anyone noticing. Costs: two or three suggestions for such a postcode; the
     employer chooses. Revisit when employers complain about too many suggestions.
