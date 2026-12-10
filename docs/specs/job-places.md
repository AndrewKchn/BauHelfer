# Spec: Job places (#41)

Status: **agreed** for iteration 1. I decided the questions below on 2026-12-10, before any
tests.

## Goal

The job map (#42) needs a point for every job, and the "Near me" filter needs a distance.
A job gets the point of its **place**, not of its address: the centre of its Munich district,
or later (iteration 2) of its town around Munich. No address is sent to a geocoding service,
and the map cannot show where the building is: the address stays visible only to accepted
workers (contacts.md).

The ticket grows in three iterations, one section each:

1. Centres of the 25 districts: `Job.map_point`, latitude / longitude removed (this section).
2. Towns around Munich: new places with centres, one "outside the city" entry in the filter.
3. Search by postcode or name in the job form.

## Mockups

| Mockup | Planned | Now | Decision |
|---|---|---|---|
| Post a job | the address is found on the map, the district is shown under it ("Found on the map · Schwabing-West") | the employer picks the place; iteration 3 lets them find it by postcode or name | D1, D4 |
| Map | markers spread at the jobs' addresses | every job of a place stands on the same point; how the map shows several jobs on one point is decided in #42 | D1 |
| Map | "Schwabing-West · 1,2 km" on the job card | the distance is to the place's centre, not the address (#42) | D1 |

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
