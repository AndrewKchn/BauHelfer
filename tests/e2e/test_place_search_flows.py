"""E2E tests: the place search of the job form in a real browser (Chromium via Playwright) (#179).

The Django test client checked the suggestions' HTML and the HTMX attributes (#41,
docs/specs/job-places.md R14-R17); here the browser types, waits for HTMX, taps or uses the
keyboard, and static/js/place_search.js writes the choice into the hidden plain list that the
form sends. Without JavaScript the plain list must still work (R15).
"""

import datetime
import re

import pytest
from django.utils import timezone
from playwright.sync_api import expect

from apps.jobs.models import Job

from .helpers import PASSWORD, PHONE, assert_fits_the_screen, make_employer

pytestmark = [pytest.mark.django_db, pytest.mark.story(179)]

NEXT_WEEK = timezone.localdate() + datetime.timedelta(days=7)


def fill_job_form_except_the_place(page):
    """Fill in every field of the job form but the location, with valid values."""
    page.get_by_label("Job type").select_option(label="Carrying materials")
    page.get_by_label("Description").fill("Carry tiles to the third floor.")
    page.get_by_label("Address").fill("Leopoldstraße 50")
    page.get_by_label("Date").fill(NEXT_WEEK.isoformat())
    page.get_by_label("Start time").fill("07:30")
    page.get_by_label("Hours").fill("4")
    page.get_by_label("Workers needed").fill("3")
    page.get_by_label("Hourly rate, €").fill("20.00")


def open_new_job_form(page):
    """Log in through the login page as the employer and open "Post a job"."""
    page.goto("/accounts/login/")
    page.get_by_label("Email").fill("anna@example.com")
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Log in").click()
    expect(page.get_by_role("heading", name="My jobs")).to_be_visible()
    page.goto("/jobs/new/")


def test_employer_finds_a_place_by_postcode_and_publishes_on_a_phone(page):
    """An employer finds the place by postcode, then moves the job outside the city.

    1. Create an employer, set a 360 x 740 phone screen, log in, open "Post a job"
    2. Fill in the form; type "8136" in Location
    3. Expect: the suggestions Sendling and Sendling-Westpark (81369 is in both), then
       "Another place outside the city"
    4. Tap Sendling-Westpark, click "Publish job"
    5. Expect: the job is saved in Sendling-Westpark; the edit page's Location shows
       "Sendling-Westpark" (R17)
    6. Type "xyz" in Location
    7. Expect: "Nothing found" and "Another place outside the city"
    8. Tap "Another place outside the city", click "Save changes"
    9. Expect: the job is saved "outside the city"; its edit page's Location shows
       "Another place outside the city"
    10. Expect: no page on the way is wider than the screen
    """
    make_employer()
    page.set_viewport_size(PHONE)
    open_new_job_form(page)
    fill_job_form_except_the_place(page)
    location = page.get_by_role("searchbox", name="Location")
    suggestions = page.locator("#place-suggestions").get_by_role("button")

    location.fill("8136")

    # Each suggestion's name is the place and its postcodes, on two lines.
    expect(suggestions).to_have_count(3)
    expect(suggestions.nth(0)).to_have_accessible_name(re.compile(r"^Sendling 8"))
    expect(suggestions.nth(1)).to_have_accessible_name(
        re.compile(r"^Sendling-Westpark 8")
    )
    expect(suggestions.nth(2)).to_have_text("Another place outside the city")
    assert_fits_the_screen(page)

    suggestions.nth(1).click()
    expect(location).to_have_value("Sendling-Westpark")
    page.get_by_role("button", name="Publish job").click()

    expect(page).to_have_url(re.compile(r"/jobs/\d+/edit/#photos$"))
    job = Job.objects.get()
    assert job.place == "sendling_westpark"
    expect(location).to_have_value("Sendling-Westpark")

    location.fill("xyz")

    expect(page.locator("#place-suggestions")).to_contain_text("Nothing found")
    expect(suggestions).to_have_count(1)
    expect(suggestions).to_have_text("Another place outside the city")
    assert_fits_the_screen(page)

    suggestions.click()
    page.get_by_role("button", name="Save changes").click()

    expect(page.get_by_text("Job saved.")).to_be_visible()
    job.refresh_from_db()
    assert job.place == "outside_munich"
    page.goto(f"/jobs/{job.pk}/edit/")
    expect(location).to_have_value("Another place outside the city")
    assert_fits_the_screen(page)


def test_employer_chooses_a_place_with_the_keyboard(page):
    """Enter chooses the first suggestion; Tab reaches the others, Enter chooses one.

    1. Create an employer, set a 360 x 740 phone screen, log in, open "Post a job"
    2. Fill in the form, so that a sent form would publish the job
    3. Type "8136" in Location, wait for the suggestions, press Enter
    4. Expect: Location shows "Sendling", the plain list holds "sendling", the form was
       not sent (still on "Post a job", no job saved), the suggestions are gone
    5. Type "Ottob", wait for the suggestion, press Tab
    6. Expect: the suggestion "Ottobrunn" has the focus
    7. Press Enter
    8. Expect: Location shows "Ottobrunn", the plain list holds "ottobrunn"
    """
    make_employer()
    page.set_viewport_size(PHONE)
    open_new_job_form(page)
    fill_job_form_except_the_place(page)
    location = page.get_by_role("searchbox", name="Location")
    plain_list = page.locator("#id_place")
    suggestions = page.locator("#place-suggestions").get_by_role("button")

    location.fill("8136")
    expect(suggestions).to_have_count(3)
    location.press("Enter")

    expect(location).to_have_value("Sendling")
    expect(plain_list).to_have_value("sendling")
    expect(page).to_have_url(re.compile(r"/jobs/new/$"))
    assert not Job.objects.exists()
    expect(suggestions).to_have_count(0)

    location.fill("Ottob")
    ottobrunn = suggestions.filter(has_text="Ottobrunn")
    expect(ottobrunn).to_be_visible()
    location.press("Tab")

    expect(ottobrunn).to_be_focused()

    page.keyboard.press("Enter")

    expect(location).to_have_value("Ottobrunn")
    expect(plain_list).to_have_value("ottobrunn")


def test_job_form_without_javascript_keeps_the_plain_list(new_context):
    """Without JavaScript the job form shows the plain location list, and it works.

    1. Create an employer; open a 360 x 740 phone with JavaScript off, log in
    2. Open "Post a job"
    3. Expect: Location is the plain list (a combobox), the search field is hidden
    4. Fill in the form, choose "Sendling-Westpark" in the list, click "Publish job"
    5. Expect: the job is saved in Sendling-Westpark
    """
    make_employer()
    page = new_context(viewport=PHONE, java_script_enabled=False).new_page()
    open_new_job_form(page)

    expect(page.get_by_role("combobox", name="Location")).to_be_visible()
    # Not found by the name "Location": without JavaScript the label stays on the list.
    expect(page.locator("#place-search-input")).to_be_hidden()

    fill_job_form_except_the_place(page)
    page.get_by_role("combobox", name="Location").select_option(
        label="Sendling-Westpark"
    )
    page.get_by_role("button", name="Publish job").click()

    expect(page).to_have_url(re.compile(r"/jobs/\d+/edit/#photos$"))
    assert Job.objects.get().place == "sendling_westpark"
