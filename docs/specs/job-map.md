# Spec: job map and "Near me" (#42)

Status: **draft** for iteration 4 (#191); iterations 1–3 built. I decided D1–D3 on 2026-12-13 and accepted Claude's defaults D4–D9 the
same day, before any tests. Iteration 2 came from my manual check of iteration 1 (D10): I
decided D10 and accepted D11–D17 on 2026-12-13, before its tests.

## Goal

A worker sees the open jobs on a map of Munich and finds the ones near them. Every job stands
on the centre of its place (#41, [job-places.md D1](job-places.md#decisions)), never on its
address. The ticket grows in three iterations, one section each:

1. **"Near me"** in the job filters: the jobs within 3, 5, 10 or 20 km of the worker, with the
   distance on the card.
2. **A radius around a place**: the worker finds their district or town by postcode or name
   in the filters and sees the jobs within 3–20 km of it; a hint when nothing is near.
3. **The map** on its own page, `/jobs/map/`: one marker per place, a popup with links to its
   jobs.

## Mockups

`docs/mockups/map.png`. The mockups are drafts; simple code and ease of use come first.

| Mockup | Planned | Now | Decision |
|---|---|---|---|
| Map | price markers spread at the jobs' addresses | one round marker per place with the number of its jobs; the prices are in the popup | D3 |
| Map | a dashed circle of the radius around "me" | only the point "me"; no circle | D7 |
| Map | a card of the chosen job at the bottom of the map | a popup above the marker, one line per job | D3 |
| Map | "Schwabing-West · 1,2 km" | the distance to the centre of the job's place, not its address | D5 |
| Map | "Near me", "within 5 km" and "6 jobs" above the map | the same, plus the other filters of the list (date, type, location) | D2 |
| Map | tabs "List" / "Map" | two links that keep the filters | D2 |
| Map | the map right under "Near me" | on a phone the map stands under all the filters and is reached by scrolling; from 1024 px the filters are a column on its left (found on the screenshots, kept: one filter template for both pages) | D2 |

## Iteration 1: "Near me"

### Requirements

R1. `places.py`: `distance_km(a, b)`, the distance in km between two points `(latitude,
    longitude)` along the earth's surface (haversine formula, earth radius 6371 km).
R2. `places.py`: `places_within(point, km)`: a dict of every place with a centre whose centre
    is at most `km` from `point`, with its distance. "Outside the city" has no centre and is
    never in it (D6).
R3. `JobFilterForm` gets two fields (D1):
    - `near`: the worker's point as `"48.15,11.46"`, two numbers with at most 2 decimals
      (about 1 km), latitude −90…90, longitude −180…180. Hidden in the form; filled by the
      button "Near me".
    - `km`: "within" 3, 5, 10 or 20 km (D4); empty means 5. Changed by D12: a first choice
      "Only this place"; empty means 5 only with `near`.
R4. With a valid `near`, `filter()` keeps only the jobs whose place is in `places_within(near,
    km)`: one `place__in` in the same database query, so the pagination and the count stay
    right. Jobs "outside the city" drop out (D6). `near` combines with the other filters
    ("and"), like them (job-list.md R13).
R5. An invalid `near` (`moon`, `48.1`, `48.123,11.5`, `91,0`) or `km` (`7`) is ignored, like
    any value not in a list (job-list.md R16): an invalid `near` filters nothing, an invalid
    `km` counts as empty (5 km). `km` without `near` changes nothing.
    `has_filters` is true with a valid `near`, so "Reset filters" is shown.
R6. The form gives the distance of each job's place: `distance_of(place)` → km or `None`.
    The job card shows "· 1.2 km" after the place when `near` is on, rounded to one decimal
    in the reader's number format (D7). The order stays by date (D8).
R7. The button "Near me" and the drop-down "within" stand above the filters. The button is
    added by a few lines of script, so without JavaScript it is not there and the other
    filters work (D9). On a tap the script asks the browser for the position
    (`navigator.geolocation`), rounds it to 2 decimals and sends the filter form with
    `near` filled. With `near` on, the button reads "Near me ✓" and a link "Turn off" removes
    `near` and keeps the other filters. Changed by D12: "within" moves next to the location
    field (R25).
R8. When the position is refused or cannot be found, a line under the button says: "Location
    not available. Choose a location in the filter instead." (D9). Nothing is sent.
R9. The new strings are translated into all 7 languages.

### Out of scope

- A radius around a chosen place: iteration 2. The map: iteration 3.
- Sorting by distance (D8); distance by road or public transport (D5).
- Remembering the position between visits: every visit asks again.

### Acceptance criteria

Unit tests:

AC1. `distance_km` from Marienplatz (48.137, 11.575) to Munich Airport (48.354, 11.786) is
     29 km ± 0.5; the distance from a point to itself is 0; `distance_km(a, b)` equals
     `distance_km(b, a)`.
AC2. `places_within(Sendling's centre, 3)` holds Sendling (0 km) and Sendling-Westpark, not
     Freising; no result ever holds "outside the city"; with 20 km from Marienplatz it holds
     all 25 districts.
AC3. `JobFilterForm(near="48.12,11.55", km="3")` keeps a job in Sendling and drops one in
     Bogenhausen and one "outside the city"; with `km="20"` Bogenhausen stays.
AC4. Each invalid `near` and `km` of R5 filters nothing; `km` alone filters nothing; empty
     `km` with `near` works as 5 km.
AC5. `has_filters` is true with `near` alone; `distance_of` gives a job's distance with `near`
     on and `None` without it.

Integration tests:

AC6. The job list with `?near=48.12,11.55&km=3` shows the Sendling job with "km" on its card,
     not the Bogenhausen job; the count says 1.
AC7. `?near=48.12,11.55&job_type=<other type>` finds nothing ("and"); "Reset filters" is shown.
AC8. The list page has the "Near me" script and the "within" drop-down; the button's text and
     the error line are in the page for the script, translated.

The tap on "Near me" in a browser (permission, position) is checked by hand on screenshots
and by the M7 test ticket #179.

## Iteration 2: a radius around a place

My manual check of iteration 1 on a laptop: the browser placed me in another city, from my IP
address, and the list was empty without saying why. A phone with GPS is rarely that wrong,
but a worker at home on a laptop is. So "near" gets a second centre: a place the worker
finds by postcode or name (D10). Numbered after iteration 3, which was written first.

### Requirements

R18. The filter's location list has all places in the groups of the job form
     (job-places.md R8): "All locations", "Munich" (the 25 districts), "Around Munich" (the
     44 towns), and "Outside the city" last (D11). A town filters to that town; "Outside the
     city" still keeps every job in a town or outside the city (job-places.md D12).
R19. `km` gets a first choice "Only this place", the empty value (D12). Without a valid
     `near`, an empty or invalid `km` is "Only this place", so the location filter works as
     before. With a valid `near`, an empty or invalid `km` is 5 km (R5).
R20. With a place that has a centre, a radius and no `near`, `filter()` keeps the jobs whose
     place is in `places_within(the place's centre, km)`, the place itself included: one
     `place__in`, as in R4. "Outside the city" has no centre: its radius is ignored (D14).
     A radius without a place filters nothing.
R21. With a valid `near` the place is ignored (D13); the "Near me" script empties the
     location before it sends the form.
R22. `distance_of()` measures from the centre of the radius, the worker's point or the chosen
     place's centre: with Sendling and 3 km a Sendling-Westpark card says "· 2.0 km"; a
     Sendling card says nothing ("· 0.0 km" under the chosen place says nothing; found on
     the screenshots). Without a radius it gives `None`. Changes D7.
R23. `place_search` answers everyone, guests included (D15). With `for=filter` its last
     button is "Outside the city" instead of "Another place outside the city" (D16).
R24. With JavaScript the filter's location list is replaced by a search field "Postcode or
     place", which asks `place_search?for=filter` as the job form does (job-places.md R15,
     R16). A tap writes the place into the hidden list; an emptied field means "All
     locations"; after "Show" the field holds the chosen place's name. Without JavaScript
     the list stays. The script of both forms lives in one file, `static/js/place_search.js`
     (D18).
R25. "within" stands next to the location field and is there without JavaScript too; the
     "Near me" row keeps only the button and "Turn off".
R26. An empty list with a radius says "No jobs within 5 km. Try a bigger radius.", with
     `near` on "No jobs within 5 km. Try a bigger radius or turn off Near me.", instead of
     "No jobs match these filters." (D17).
R27. The error line of R8 stays: it already sends the worker to the location field. The new
     strings are translated into all 7 languages.

### Out of scope

- A postcode's own point: a postcode finds its places, the radius starts at a place's
  centre (job-places.md D4).
- Remembering the chosen place between visits.

### Acceptance criteria

Unit tests:

AC16. The filter's location values are "", the 25 districts, the 44 towns, "outside_munich",
      in groups; `km` offers "", 3, 5, 10, 20; the empty form has `km` "", the form with
      only a valid `near` has `km` "5".
AC17. `place=sendling&km=3` keeps the jobs in Sendling and Sendling-Westpark and drops those
      in Bogenhausen and "outside the city"; `place=sendling` alone keeps only Sendling.
AC18. `place=ottobrunn` keeps only Ottobrunn; `place=outside_munich&km=5` keeps the towns and
      "outside the city", as without `km`; `km=5` alone filters nothing.
AC19. `near=48.12,11.55&km=3&place=bogenhausen` keeps Sendling and drops Bogenhausen: `near`
      wins.
AC20. `distance_of(sendling_westpark)` with `place=sendling&km=3` is about 2.0 km; with
      `place=sendling` alone it is `None`. `near=moon&place=sendling` keeps only Sendling.

Integration tests:

AC21. `place_search?q=8136` answers 200 to a guest and a worker; with `for=filter` the last
      button is "Outside the city", without it "Another place outside the city".
AC22. The list with `place=sendling&km=3` shows the Sendling-Westpark job with "· 2.0 km".
AC23. An empty list with `place=sendling&km=3` says "No jobs within 3 km. Try a bigger
      radius."; with `near` on, the sentence with "turn off Near me"; with only a job type
      chosen, "No jobs match these filters."
AC24. The list has the search field with `hx-get` to `place_search` and `for=filter`, the plain
      location list, "within" outside the hidden "Near me" row, and loads
      `js/place_search.js`; the job form loads it too, and its inline search script is gone.

The taps (a suggestion, "Near me" emptying the location) are checked by hand on screenshots
and by #179.

## Iteration 3: the map

### Requirements

R10. A page `/jobs/map/` (URL name `job_map`), `JobMapView`, for everyone, guests included,
     like the list (job-list.md D1) (D2). It reads the same `JobFilterForm` and shows the
     same jobs as the list (open, not started, filtered), all of them, no pages.
R11. Above the map: the tabs "List" / "Map", two links to `home` and `job_map` with the same
     query string, so the filters stay; the "Near me" button and "within"; the filters; the
     count "6 jobs" (D2).
R12. The jobs are grouped by place (D3): one group per place with a centre, its jobs in the
     list's order. Jobs "outside the city" are in no group; when there are any, a line above
     the map says "2 jobs outside the city are only in the list" with a link to the list
     with the same filters.
R13. The template renders, for every group, a hidden popup: the place's name and one line per
     job (job type, rate per hour, date and time, and the distance with `near` on), each a
     link to the job's page. The groups' centres and numbers go to the script with
     `json_script` (D3).
R14. The map (Leaflet 1.9.4, files in `static/leaflet/`, no CDN; tiles from
     `tile.openstreetmap.org` with "© OpenStreetMap contributors" in the corner): one round
     marker per group with the number of its jobs; a tap opens its popup (at most 300 px
     high, then it scrolls). With `near` on, a point "You" marks the worker's rounded
     position. The map shows all markers (and "You"); with no marker it shows Munich.
R15. The script is a few lines in the template: it builds the map and the markers; every text
     and link comes from the template.
R16. The job list gets the same tabs "List" / "Map" (R11).
R17. The new strings are translated into all 7 languages.

### Out of scope

- A marker per job or per address (job-places.md D1); clusters (D3).
- Map tiles from our own server or another provider.

### Acceptance criteria

Unit tests:

AC9. Grouping three jobs in Sendling, one in Moosach and one "outside the city" gives two
     groups, Sendling with 3 jobs and Moosach with 1, each with its centre, and 1 job
     without a point.

Integration tests:

AC10. `/jobs/map/` answers 200 to a guest, a worker and an employer.
AC11. With two jobs in Sendling and one in Moosach, the page has the points of Sendling (2) and
      Moosach (1) in its `json_script` data, and Sendling's popup links to both its jobs.
AC12. A job "outside the city" is not in the data; the line "1 job outside the city is only in
      the list" links to the list with the same filters.
AC13. The filters work on the map as in the list: `?near=48.12,11.55&km=3` keeps Sendling and
      drops Moosach; the tab "List" links to `/?near=48.12,11.55&km=3`.
AC14. The page loads `leaflet.js` and `leaflet.css` from our static files and shows the OSM
      attribution.
AC15. The job list has the tab "Map" to `/jobs/map/` with its filters.

The map itself (tiles, marker taps, popups) is checked by hand on screenshots and by #179.

## Iteration 4: the map next to the list on laptops (#191)

On a laptop the job list was 1152 px wide, shifted right of where every other page stands,
and the map was a tab away. I tried a local draft and chose three columns (D19).

### Requirements

R18. From 1366 px (D23) the job list page has three columns: the filters, the list, the map
     (D19). Below 1366 px the page stays as it was (job-list.md D13, R16 here).
R19. The list column has the site's standard width, 46rem, and stands where the content of
     the other pages stands; the side columns share the rest; the filters keep 16rem and
     stand next to the list (D20). The title and the count stand over the list (D24).
R20. The map shows the markers of the list's current page (D21), with the popups of R13 and
     "You" of R14; it stays in place while the list scrolls, 60% of the window high (D22).
R21. From 1366 px the tabs "List" / "Map" are hidden; `/jobs/map/` stays as it is (D24).
R22. Below 1366 px the map box is hidden and its script stops before building the map, so
     no OpenStreetMap tile is loaded (D19).
R23. The map box, its popups, its data and its script are one partial,
     `jobs/_job_map.html`, included by the list and the map page; one function builds the
     map's context for both views (R15).
R24. From 1366 px the header of every page has the logo over the list's filters and the menu at
     the map's right edge (D26). Below 1366 px the header stays as it was.

### Out of scope

- A map next to the list between 1024 and 1366 px (under 200 px wide there, D19).
- A marker for a hovered card; zooming to the list's markers by hand (D25).

### Acceptance criteria

Unit tests:

AC16. The map's context for two jobs in Sendling and one in Moosach, with "Near me" on, holds
      Sendling (2) and Moosach (1) and the worker's point as "you".

Integration tests:

AC17. The job list loads `leaflet.js` and `leaflet.css` and has the map box with the OSM
      script; its `json_script` data holds the points of the page's jobs.
AC18. With 21 open jobs, page 2 of the list has in its map data only the job of page 2.
AC19. The map box on the list is hidden below 1366 px and the tabs are hidden from 1366 px
      (their classes); `/jobs/map/` still passes AC10–AC15.
AC20. The landing page, the job list and the map page have the header's paddings of D26, only
      from 1366 px (their classes).

No tile on a phone (R22) and the layout (R19, R24) are checked by hand on screenshots at 360 and
1440 px.

## Decisions

D1. **"Near me" is computed on the server, from a point rounded to about 1 km** (mine,
    2026-12-13). The browser sends `?near=48.15,11.46`; Python finds the places within the
    radius in `JobFilterForm`, so the list and the map filter the same way, "near" combines
    with the other filters, and the Django test client tests it. The rounding hides the home:
    a job stands on its place's centre anyway, so a finer point gains nothing. Rejected:
    computing in the browser (the position never leaves the phone, but the logic is ~25 lines
    of JavaScript that only E2E can test); choosing "I am in…" instead of the position (no
    permission, but not "near me": a worker on a site in another district must type it).
    Costs: the rounded point is in Render's request logs and in the browser history, and a
    shared link shows it (for `docs/SECURITY.md`); our own log has no query string
    (request-logging.md R3). Revisit when the list needs a distance finer than a district.
D2. **The map has its own page, `/jobs/map/`** (mine, 2026-12-13). Each view does one thing;
    the tabs are links that keep the query string, so the filters stay. Leaflet and the
    tiles load only for those who open the map, so a guest's IP reaches OpenStreetMap only
    then. Rejected: a switch on the home page (`/?view=map`, one view with branches); the
    map above the list (tiles for every visitor, half the phone screen). Costs: a new URL
    and view; the filters stand above both pages. Revisit when workers use only the map.
    Changed by #191 (D19): from 1366 px the list loads the map too.
D3. **One marker per place with the number of its jobs; the popup lists them** (mine,
    2026-12-13). After #41 all jobs of a place share its centre, so markers per job would lie
    on top of each other. Python groups the jobs, the template renders each popup (translated,
    escaped by Django), and a few lines of script only place the markers. Rejected: price
    markers spread around the centre (made-up points that look like real ones); the plugin
    Leaflet.markercluster (a new dependency doing the same for identical points). Costs: no
    price on the map before a tap; a long popup for a place with many jobs (it scrolls).
    Revisit when places get points of their own (job-places.md D1).
D4. **Radius 3, 5, 10 or 20 km, 5 by default** (Claude's default, accepted). A district is
    3–4 km across, so less than 3 km finds little; 20 km reaches the towns around Munich.
    Revisit when workers ask for another radius.
D5. **The distance is straight, from the worker's point to the centre of the job's place**
    (Claude's default, accepted). A job has no other point (job-places.md D1); roads and
    transport are not counted. Revisit with D1.
D6. **With "Near me", jobs "outside the city" drop out** (Claude's default, accepted). They
    have no point (job-places.md D5), so no distance; showing them would put a job anywhere
    in Bavaria inside "5 km". Revisit with job-places.md D3.
D7. **The distance is shown, "· 1.2 km", only with "Near me" on** (Claude's default,
    accepted), on the card and in the popup, as in the mockup. Without the radius circle of
    the mockup: the markers inside or outside it say the same. Revisit when the distance
    becomes misleading for big places.
D8. **The order stays by date** (Claude's default, accepted; job-list.md D3). For a worker
    "when" matters more; the radius already limits "where". Revisit when workers ask to
    sort by distance.
D9. **"Near me" needs JavaScript; refused location gets a line, not an error page** (Claude's
    default, accepted). Without JavaScript the position cannot be read, so the button is
    added by the script and the other filters keep working. A refused or failed position is
    common, so the line says what to do instead. Revisit with D1.
D10. **A radius around a place found by postcode or name** (mine, 2026-12-13; option B). My
     check of iteration 1 on a laptop gave a point in another city. The place search of #41
     already finds districts and towns by postcode or name, so the filter gets it too.
     Rejected: a radius around a place from the plain list only (A: no postcodes); nothing
     (C: a worker without a right position cannot find "near"). Costs: `place_search`
     opens to everyone (D15); the filter takes every town (D11); a second search field
     needs the same script (D18). Revisit when workers ask for their street or postcode
     point.
D11. **The filter lists every place, in the job form's groups** (Claude's default, accepted).
     The search writes a town into the list, so the list must hold it. "Outside the city"
     keeps its meaning. Changes job-places.md R9 and D12.
D12. **"within" has "Only this place" first** (Claude's default, accepted). Without a radius
     the location filter works as before; with "Near me" the radius is 5 km by default, as
     in iteration 1. One drop-down for both centres. Changes R3, R7 and D7.
D13. **One centre: "Near me" wins over a place** (Claude's default, accepted). Two centres at
     once have no meaning; the button empties the location, and in a hand-made address
     `near` wins.
D14. **No radius around "Outside the city"** (Claude's default, accepted). It has no centre
     (job-places.md D5).
D15. **`place_search` answers everyone** (Claude's default, accepted). The job list is public,
     so its search must be. Its data are public and it asks no database query. Changes
     job-places.md D18.
D16. **The filter's last suggestion is "Outside the city"** (Claude's default, accepted): in
     the filter it means every job outside, not "another place". An emptied field means
     "All locations".
D17. **A hint for an empty list with a radius** (mine, 2026-12-13, after the laptop check;
     Claude's wording, accepted). "No jobs match these filters." does not say that
     everything is far away. The error line of R8 stays as it is (Claude's default): it
     already points to the location field.
D18. **One script file for both search fields** (Claude's default). The job form's inline
     script (#41) and the filter's would be the same ~25 lines; one file, read by both
     pages through `data-` attributes, keeps one copy to fix. Revisit when the two fields
     must behave differently.
D19. **From 1366 px the list has the map on its right, the filters on its left** (mine,
     2026-12-14, after a local draft). A laptop has room for both, so the worker sees the
     jobs and where they are without switching tabs. Rejected: the filters above the list
     (half of the screen empty); keeping the tabs (a switch to see the map). From 1366 px,
     not 1024: with the standard middle the map would be under 200 px at 1280. Costs:
     OpenStreetMap sees the IP of every list visitor from 1366 px, not only of those who
     open the map (for `docs/SECURITY.md`); the list page loads `leaflet.js` on every
     screen, from our server, though only laptops use it. Changes D2.
D20. **The list in the middle at the site's standard width; the sides adapt** (mine,
     2026-12-14). The list stands exactly where the content of every other page stands, so
     the site does not jump between pages; the filters stay next to the list, the map takes
     what is left. Revisit when the list needs more width than other pages.
D21. **The map shows the list's current page** (mine, 2026-12-14; option A). The map then
     says where the jobs I am reading are; it never shows a marker whose jobs are on another
     page. Rejected: all found jobs (B: a marker "Sendling 5" next to a page with 2 of
     them, and one more query). Costs: the jobs of other pages are not on the map; the map
     page still shows them all. Revisit when workers look for jobs mostly on the map.
D22. **The map is 60% of the window high, at least 20rem, and stays in place** (Claude's
     default, accepted 2026-12-14: the 65vh of the map page was too high next to the
     list). Revisit with D25.
D23. **1366 px is a named breakpoint, `wide:`, in `tailwind/input.css`** (Claude's default).
     The draft's `min-[1366px]:` came after `lg:` in the built CSS (Tailwind sorts px and rem
     apart), so `lg:` won; a named breakpoint in rem (85.375rem) sorts with the others and
     says what it is. Revisit when another page needs the same layout.
D24. **The title and the count stand over the list; no tabs from 1366 px** (Claude's
     default). Over the full width they stood at the screen's edges. The map page keeps its
     URL for phones and shared links. Revisit when the map page is not used.
D25. **The map fits all its markers, as on the map page** (Claude's default). A narrow, tall
     map zooms out further than needed; with one page of jobs that is rarely more than
     Munich. Revisit when workers say the map is too far out.
D26. **From 1366 px the header spans the job list's columns** (mine, 2026-12-14, after
     trying three versions locally). With the filters on the left the logo at the screen's
     edge stood apart from everything. The logo now starts at the filters' left edge and
     the menu ends at the map's right edge, on every page, so the header stays in place when
     the worker moves between pages. Rejected: leaving it (A); the header at the content's
     width, 46rem (B: the filters stick out left of the logo); a centred 83rem header (C:
     the menu far from the map's edge on wide screens). Costs: on other pages the logo stands
     left of their 46rem content; the left padding repeats the list's column widths
     (16rem + 1.5rem + 23rem) in `base.html`. Revisit when the list's columns change.
