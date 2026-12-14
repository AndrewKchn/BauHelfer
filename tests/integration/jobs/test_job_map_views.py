"""Integration tests: the job map page, through the Django test client (#42, iteration 3),
and the map next to the list on laptops (#191, iteration 4).

Spec: docs/specs/job-map.md (R10-R16, AC10-AC15, decisions D2, D3; R18-R24, AC17-AC20,
decisions D19, D21, D26). The map itself (tiles, taps on markers, popups opening) runs
JavaScript, so it is checked by hand and by #179.
"""

import datetime
import json
import re

import pytest
from django.urls import reverse
from django.utils import timezone
from pytest_django.asserts import assertContains, assertNotContains

from apps.jobs.models import Job
from tests.support.factories import NEXT_WEEK, make_employer, make_job, make_worker
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(42)]

# The worker's rounded point in Sendling: 0.6 km from Sendling's centre, 7.5 km from
# Moosach's.
NEAR_SENDLING = {"near": "48.12,11.55", "km": "3"}


def map_data(response):
    """The data the map's script reads, from the page's json_script."""
    found = re.search(
        r'<script id="map-data" type="application/json">(.*?)</script>',
        response.content.decode(),
        re.DOTALL,
    )
    return json.loads(found.group(1))


def popup(response, place):
    """The HTML of one place's popup."""
    html = response.content.decode()
    start = html.index(f'<div id="popup-{place}"')
    return html[start : html.index("</ul>", start)]


@pytest.fixture
def employer():
    """An employer with a company profile."""
    return make_employer("anna@example.com")


@pytest.fixture
def jobs(employer):
    """Two jobs in Sendling, one in Moosach."""
    return {
        "sendling": [make_job(employer, place="sendling") for _ in range(2)],
        "moosach": make_job(employer, place="moosach"),
    }


# Who sees the map (R10, AC10)


def test_map_is_for_everyone(employer):
    """Guests, workers and employers all see the map, like the list.

    1. Open /jobs/map/ as a guest, a worker and an employer
    2. Expect: 200 for each
    """
    for visitor in (Visitor(), Visitor(make_worker()), Visitor(employer)):
        assert visitor.get("job_map").status_code == 200


# Markers and popups (R12, R13, AC11)


def test_one_marker_per_place_with_its_number_of_jobs(jobs):
    """Two jobs in Sendling and one in Moosach give two markers, 2 and 1 (D3).

    1. Make two jobs in Sendling and one in Moosach
    2. As a guest, open the map
    3. Expect: in the script's data, Sendling with 2 at its centre and Moosach with 1;
       no "You" without "Near me"; the count "3 open"
    """
    response = Visitor().get("job_map")
    data = map_data(response)

    assert [
        (place["id"], place["name"], place["count"]) for place in data["places"]
    ] == [("sendling", "Sendling", 2), ("moosach", "Moosach", 1)]
    assert data["places"][0]["at"] == [48.115, 11.547]
    assert data["you"] is None
    assertContains(response, "3 open")


def test_popup_links_to_each_job_of_its_place(jobs):
    """Sendling's popup names the place and links to both its jobs (Done when: popup links).

    1. Make the jobs
    2. As a guest, open the map
    3. Expect: Sendling's popup has "Sendling" and links to its two jobs, not to Moosach's
    """
    html = popup(Visitor().get("job_map"), "sendling")

    assert "Sendling" in html
    for job in jobs["sendling"]:
        assert f'href="/jobs/{job.pk}/"' in html
    assert f'href="/jobs/{jobs["moosach"].pk}/"' not in html


def test_map_shows_only_the_jobs_the_list_shows(employer):
    """A cancelled job and one that was yesterday are not on the map, as on the list (R10).

    1. Make an open job in Sendling, a cancelled one in Moosach, one in Laim yesterday
    2. Open the map
    3. Expect: only Sendling has a marker
    """
    make_job(employer, place="sendling")
    make_job(employer, place="moosach", status=Job.Status.CANCELLED)
    make_job(
        employer,
        place="laim",
        date=timezone.localdate() - datetime.timedelta(days=1),
    )

    data = map_data(Visitor().get("job_map"))

    assert [place["id"] for place in data["places"]] == ["sendling"]


# Jobs outside the city (R12, AC12)


def test_jobs_outside_the_city_are_sent_to_the_list(jobs, employer):
    """A job outside the city has no marker; a line links to the list with the filters.

    1. Make the jobs and one "outside the city" (demolition, like the others)
    2. Open the map with job type demolition
    3. Expect: no marker for it; "1 job outside the city is only in the list" linking to
       the list with job type demolition
    """
    make_job(employer, place="outside_munich")

    response = Visitor().get("job_map", data={"job_type": "demolition"})

    assert "outside_munich" not in [p["id"] for p in map_data(response)["places"]]
    assertContains(
        response,
        '<a href="/jobs/?job_type=demolition" class="link">'
        "1 job outside the city is only in the list</a>",
        html=True,
    )


def test_no_line_without_jobs_outside(jobs):
    """Without jobs outside the city there is no line about them.

    1. Make the jobs, none outside
    2. Open the map
    3. Expect: no "outside the city is only in the list"
    """
    assertNotContains(Visitor().get("job_map"), "only in the list")


# The filters on the map (R10, R11, AC13)


def test_near_me_filters_the_map_and_marks_you(jobs):
    """3 km from the worker in Sendling: Sendling stays, Moosach goes, "You" is marked.

    1. Make the jobs
    2. Open the map with near 48.12,11.55 and 3 km
    3. Expect: only Sendling in the data; "you" is the worker's point; the popup shows
       "· 0.6 km"
    """
    response = Visitor().get("job_map", data=NEAR_SENDLING)
    data = map_data(response)

    assert [place["id"] for place in data["places"]] == ["sendling"]
    assert data["you"] == [48.12, 11.55]
    assert data["you_label"] == "You"
    assert "· 0.6 km" in popup(response, "sendling")


def test_reset_filters_stays_on_the_map(jobs):
    """ "Reset filters" on the map leads back to the map, not to the list.

    1. Open the map with job type demolition
    2. Expect: "Reset filters" links to /jobs/map/
    """
    response = Visitor().get("job_map", data={"job_type": "demolition"})

    assertContains(
        response,
        f'<a href="{reverse("job_map")}" class="link">Reset filters</a>',
        html=True,
    )


# The tabs (R11, R16, AC13, AC15)


def test_tabs_keep_the_filters_on_both_pages(jobs):
    """ "List" and "Map" link to each other with the same filters; the page is marked.

    1. Open the map, then the list, each with near 48.12,11.55, 3 km and page 2 of the list
    2. Expect: both have tabs to "/jobs/?near=…&km=3" and "/jobs/map/?near=…&km=3" (no page);
       the map marks "Map" as the current page, the list marks "List"
    """
    query = "?near=48.12%2C11.55&amp;km=3"  # & is written &amp; in HTML
    on_map = Visitor().get("job_map", data=NEAR_SENDLING)
    on_list = Visitor().get("home", data=NEAR_SENDLING)

    for response in (on_map, on_list):
        assertContains(response, f'href="/jobs/{query}"')
        assertContains(response, f'href="/jobs/map/{query}"')
    assertContains(on_map, 'aria-current="page">Map</a>')
    assertContains(on_list, 'aria-current="page">List</a>')


def test_tab_to_the_map_drops_the_page_number():
    """The map has no pages, so the tab does not carry ?page=.

    1. Open the list with page=1 and job type demolition
    2. Expect: the "Map" tab links to /jobs/map/?job_type=demolition
    """
    response = Visitor().get("home", data={"page": "1", "job_type": "demolition"})

    assertContains(response, 'href="/jobs/map/?job_type=demolition"')


# Leaflet and OpenStreetMap (R14, AC14)


def test_map_loads_leaflet_from_our_server_and_tiles_from_osm():
    """Leaflet comes from our static files; the tiles from OpenStreetMap, with credit.

    1. As a guest, open the map
    2. Expect: /static/leaflet/leaflet.js and leaflet.css; the OSM tile address and
       "OpenStreetMap</a> contributors"; the referrer policy for the tiles
    """
    response = Visitor().get("job_map")

    assertContains(response, "/static/leaflet/leaflet.js")
    assertContains(response, "/static/leaflet/leaflet.css")
    assertContains(response, "https://tile.openstreetmap.org/{z}/{x}/{y}.png")
    assertContains(response, "OpenStreetMap</a> contributors")
    assertContains(response, 'referrerPolicy: "strict-origin-when-cross-origin"')


# The map next to the list from 1366 px (#191, iteration 4, R18-R24, AC17-AC20)


@pytest.mark.story(191)
def test_list_has_the_map_of_its_jobs(jobs):
    """The list loads Leaflet and holds the map of its jobs (D19 changes D2).

    1. As a guest, open the job list with two jobs in Sendling and one in Moosach
    2. Expect: leaflet.js and leaflet.css from our server, the map box, the OSM tiles in
       its script; the map's data holds Sendling (2) and Moosach (1)
    """
    response = Visitor().get("home")

    assertContains(response, "/static/leaflet/leaflet.js")
    assertContains(response, "/static/leaflet/leaflet.css")
    assertContains(response, 'id="job-map"')
    assertContains(response, "https://tile.openstreetmap.org/{z}/{x}/{y}.png")
    assert [
        (place["id"], place["count"]) for place in map_data(response)["places"]
    ] == [
        ("sendling", 2),
        ("moosach", 1),
    ]


@pytest.mark.story(191)
def test_map_next_to_the_list_shows_only_its_page(employer):
    """The map next to the list shows the jobs of the list's current page (D21).

    1. Make 20 jobs in Sendling next week and one in Moosach a day later (21: two pages)
    2. As a guest, open page 1 and page 2 of the list
    3. Expect: page 1's map has only Sendling with 20 jobs; page 2's only Moosach with 1
    """
    for _ in range(20):
        make_job(employer, place="sendling")
    make_job(employer, place="moosach", date=NEXT_WEEK + datetime.timedelta(days=1))

    first = Visitor().get("home")
    second = Visitor().get("home", data={"page": 2})

    assert [(p["id"], p["count"]) for p in map_data(first)["places"]] == [
        ("sendling", 20)
    ]
    assert [(p["id"], p["count"]) for p in map_data(second)["places"]] == [
        ("moosach", 1)
    ]


@pytest.mark.story(191)
def test_map_only_from_1366_px_and_tabs_only_below(jobs):
    """Below 1366 px the list's map is hidden and builds nothing; the tabs only there.

    1. As a guest, open the job list
    2. Expect: the map's column is hidden until wide: (1366 px) and its script stops when
       the box is hidden (no tiles on a phone, R22); the tabs are hidden from wide:
    """
    response = Visitor().get("home")

    assertContains(
        response, '<aside class="hidden wide:sticky wide:top-4 wide:mt-4 wide:block">'
    )
    assertContains(response, "if (!box.offsetParent) return;")
    assertContains(response, '<div class="wide:hidden">')
    assertContains(response, 'aria-label="Show jobs as"')


def test_map_is_in_the_readers_language(jobs):
    """The tabs and the "You" label follow the reader's language.

    1. Open the map in Russian with near on
    2. Expect: the tab "Карта"; "you_label" "Вы здесь"
    """
    response = Visitor(language="ru").get("job_map", data=NEAR_SENDLING)

    assertContains(response, 'aria-current="page">Карта</a>')
    assert map_data(response)["you_label"] == "Вы здесь"


@pytest.mark.story(191)
@pytest.mark.parametrize("page", ["landing", "home", "job_map"])
def test_header_spans_the_list_columns_on_every_page(page):
    """From 1366 px the header starts over the filters and ends at the map's edge (D26).

    1. As a guest, open the landing page, the job list and the map page
    2. Expect: the header's content has the left padding of the list's filters column and
       the right padding of the map's edge, both only from wide: (1366 px)
    """
    response = Visitor().get(page)

    assertContains(
        response,
        '<div class="flex w-full items-center wide:pr-2 wide:pl-[calc(50%-41.5rem)]">',
    )
