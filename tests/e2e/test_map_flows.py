"""E2E tests: "Near me" and the job map in a real browser (Chromium via Playwright) (#179).

The Django test client checked what the server does with `?near=` and the map's data and
popups (#42, docs/specs/job-map.md); here the browser runs the scripts: "Near me" asks
navigator.geolocation and sends the rounded point (R7, R8, D1), Leaflet builds the map and
opens a marker's popup (R14). The position is made up by Playwright: a point in Sendling,
nobody's real one. Map tiles never go to tile.openstreetmap.org: the test answers them with
one grey picture, so it needs no internet and puts no load on OSM.
"""

import io
import re

import pytest
from PIL import Image
from playwright.sync_api import expect

from tests.support.factories import make_job

from .helpers import PHONE, assert_fits_the_screen, make_employer

pytestmark = [pytest.mark.django_db, pytest.mark.story(179)]

# Near Sendling's centre; the script rounds it to "48.12,11.55" (D1): Sendling 0.6 km away,
# Moosach 7.5 km, outside the 5 km that "Near me" uses by default (R5).
IN_SENDLING = {"latitude": 48.1183, "longitude": 11.5491}
OSM_TILES = "https://tile.openstreetmap.org/**"


def grey_tile():
    """A 256 x 256 PNG, the size of an OpenStreetMap tile."""
    buffer = io.BytesIO()
    Image.new("RGB", (256, 256), "lightgrey").save(buffer, "PNG")
    return buffer.getvalue()


def answer_tiles_locally(page):
    """Answer every tile request with a grey tile; return the list of their addresses."""
    tile, asked = grey_tile(), []

    def answer(route):
        asked.append(route.request.url)
        route.fulfill(status=200, content_type="image/png", body=tile)

    page.route(OSM_TILES, answer)
    return asked


def test_worker_finds_jobs_near_them_on_a_phone(new_context):
    """A guest taps "Near me": the browser's position filters the list, "Turn off" undoes it.

    1. Create a carrying job in Sendling and a demolition job in Moosach
    2. Open a 360 x 740 phone that allows the location, at a point in Sendling
    3. Open the job list
    4. Expect: "2 open"
    5. Tap "Near me"
    6. Expect: the address has near=48.12,11.55 (rounded to 2 decimals), the button reads
       "Near me ✓", "1 open": the Sendling job with "· 0.6 km", not the Moosach job
    7. Tap "Turn off"
    8. Expect: no near in the address, "2 open" again
    9. Expect: no page on the way is wider than the screen
    """
    employer = make_employer()
    make_job(employer, job_type="carrying", place="sendling")
    make_job(employer, job_type="demolition", place="moosach")
    context = new_context(
        viewport=PHONE, geolocation=IN_SENDLING, permissions=["geolocation"]
    )
    page = context.new_page()
    main = page.get_by_role("main")

    page.goto("/jobs/")
    expect(main.get_by_text("2 open")).to_be_visible()
    assert_fits_the_screen(page)

    page.get_by_role("button", name="Near me").click()

    expect(page).to_have_url(re.compile(r"[?&]near=48\.12(%2C|,)11\.55(&|$)"))
    expect(page.get_by_role("button", name="Near me ✓")).to_be_visible()
    expect(main.get_by_text("1 open")).to_be_visible()
    card = main.get_by_role("listitem")
    expect(card).to_have_count(1)
    expect(card.get_by_role("link", name="Carrying materials")).to_be_visible()
    expect(card.get_by_text("· 0.6 km")).to_be_visible()
    assert_fits_the_screen(page)

    page.get_by_role("link", name="Turn off").click()

    expect(page).not_to_have_url(re.compile(r"near="))
    expect(main.get_by_text("2 open")).to_be_visible()


def test_near_me_says_so_when_the_location_is_refused(new_context):
    """When the browser refuses the location, "Near me" shows the error line, sends nothing.

    1. Create a job in Sendling
    2. Open a 360 x 740 phone whose browser refuses every location request
    3. Open the job list, tap "Near me"
    4. Expect: "Location not available. Choose a location in the filter instead.", the
       address has no near, the job is still listed
    """
    make_job(make_employer(), place="sendling")
    page = new_context(viewport=PHONE).new_page()
    # The refusal is made in the page, not by leaving out the permission: a headed Chromium
    # gave the position without it (found with --headed). Code 1 is PERMISSION_DENIED.
    page.add_init_script(
        "navigator.geolocation.getCurrentPosition ="
        " (ok, refused) => refused({ code: 1, message: 'denied' });"
    )
    main = page.get_by_role("main")
    page.goto("/jobs/")

    page.get_by_role("button", name="Near me").click()

    expect(
        page.get_by_text(
            "Location not available. Choose a location in the filter instead."
        )
    ).to_be_visible()
    expect(page).not_to_have_url(re.compile(r"near="))
    expect(main.get_by_text("1 open")).to_be_visible()


def test_guest_opens_a_job_from_the_map_on_a_phone(page):
    """A guest opens the map, taps the Sendling marker and opens a job from its popup.

    1. Create two jobs in Sendling (demolition, carrying), one in Moosach, one outside the
       city; answer the map tiles locally
    2. Set a 360 x 740 phone screen, open the job list, tap the tab "Map"
    3. Expect: the map page; the map asked for tiles; markers "2" for Sendling and "1" for
       Moosach; "1 job outside the city is only in the list"
    4. Tap the Sendling marker
    5. Expect: its popup with "Sendling" and two job links
    6. Tap the carrying job in the popup
    7. Expect: the carrying job's page
    8. Expect: the map page is not wider than the screen
    """
    employer = make_employer()
    make_job(employer, job_type="demolition", place="sendling")
    carrying = make_job(employer, job_type="carrying", place="sendling")
    make_job(employer, place="moosach")
    make_job(employer, place="outside_munich")
    tiles = answer_tiles_locally(page)
    page.set_viewport_size(PHONE)
    main = page.get_by_role("main")

    page.goto("/jobs/")
    main.get_by_role("link", name="Map").click()

    expect(page).to_have_url(re.compile(r"/jobs/map/"))
    sendling = page.locator(".leaflet-marker-icon[title='Sendling']")
    expect(sendling).to_have_text("2")
    expect(page.locator(".leaflet-marker-icon[title='Moosach']")).to_have_text("1")
    expect(
        main.get_by_text("1 job outside the city is only in the list")
    ).to_be_visible()
    assert tiles, "the map asked for no tiles"
    assert_fits_the_screen(page)

    sendling.click()

    popup = page.locator(".leaflet-popup")
    expect(popup.get_by_text("Sendling", exact=True)).to_be_visible()
    expect(popup.get_by_role("link")).to_have_count(2)

    popup.get_by_role("link", name=re.compile("Carrying materials")).click()

    expect(page).to_have_url(re.compile(rf"/jobs/{carrying.pk}/$"))
