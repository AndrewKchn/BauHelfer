"""Integration tests: the Tabler icons on the pages (#84, docs/specs/branding.md D17, D21).

The icon tag marks each icon with Tabler's class icon-tabler-<name>, so a test finds it in
the HTML. Every icon stands left of its text and is hidden from screen readers (D15).
"""

import re

import pytest

from tests.support.factories import make_employer, make_job, make_worker
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(84)]


def element(html, opening, closing):
    """The first element that starts with the regex `opening`, up to its `closing` tag."""
    match = re.search(rf"{opening}.*?{closing}", html, re.DOTALL)
    assert match, f"no {opening} on the page"
    return match.group()


def test_menu_button_shows_the_menu_icon():
    """The menu button is Tabler's menu icon, not the "☰" character (D17).

    1. Log in as a worker and open the home page
    2. Expect: the menu's <summary> keeps its aria-label and holds the menu-2 icon, no "☰"
    """
    response = Visitor(make_worker()).get("home")

    summary = element(response.text, r"<summary\b[^>]*aria-label=", "</summary>")
    assert 'aria-label="Menu"' in summary
    assert "icon-tabler-menu-2" in summary
    assert "☰" not in summary


def test_guest_sees_icons_on_log_in_and_register():
    """A guest's two header buttons each start with an icon (D17).

    1. Open the home page as a guest
    2. Expect: "Log in" has the login icon, "Register" the user-plus icon, each before
       its word
    """
    html = Visitor().get("home").text

    log_in = element(html, r'<a href="/accounts/login/"', "</a>")
    register = element(html, r'<a href="/accounts/register/"', "</a>")
    assert log_in.index("icon-tabler-login") < log_in.index("Log in")
    assert register.index("icon-tabler-user-plus") < register.index("Register")


def test_near_me_button_has_the_pin_icon():
    """The "Near me" button starts with a map pin (D17).

    1. Open the job list
    2. Expect: the "Near me" button holds the map-pin icon before its word
    """
    html = Visitor().get("home").text

    button = element(html, r'<button type="button" id="near-me-button"', "</button>")
    assert button.index("icon-tabler-map-pin") < button.index("Near me")


def test_job_card_shows_its_job_type_icon():
    """A job card shows its job type's icon before the name (D16, D17).

    1. An employer posts a drywall job
    2. Open the job list
    3. Expect: the drywall icon (layers-subtract), hidden from screen readers, right
       before "Drywall helper"
    """
    make_job(make_employer("anna@example.com"), job_type="drywall")

    html = Visitor().get("home").text

    icon_and_name = re.search(
        r'<svg\b[^>]*icon-tabler-layers-subtract[^>]*>.*?</svg>\s*<a href="/jobs/\d+/"[^>]*>'
        r"Drywall helper</a>",
        html,
        re.DOTALL,
    )
    assert icon_and_name, "no drywall icon right before the job type"
    assert 'aria-hidden="true"' in icon_and_name.group()


@pytest.mark.parametrize(
    ("make_user", "icons"),
    [
        (make_worker, ["user", "clipboard-list", "message-circle", "logout"]),
        (
            lambda: make_employer("anna@example.com"),
            ["building", "square-plus", "briefcase", "message-circle", "logout"],
        ),
    ],
    ids=["worker", "employer"],
)
def test_every_menu_item_starts_with_an_icon(make_user, icons):
    """Each item of the menu has its icon, in the menu's order (D19).

    1. Log in as a worker, then as an employer, and open the home page
    2. Expect: every <li> of the menu holds exactly one icon, the given ones in order
    """
    html = Visitor(make_user()).get("home").text

    nav = element(html, r'<nav class="min-w-0" aria-label="Main navigation"', "</nav>")
    menu = element(nav, r'<ul class="menu dropdown-content', "</ul>")
    items = re.findall(r"<li>.*?</li>", menu, re.DOTALL)
    found = [re.findall(r"icon-tabler-([a-z0-9-]+)", item) for item in items]
    assert found == [[name] for name in icons]


@pytest.mark.parametrize(
    ("who", "page"),
    [("guest", "home"), ("guest", "job_detail"), ("employer", "my_jobs")],
)
def test_district_starts_with_the_pin_icon(who, page):
    """The district starts with the map-pin icon on every page that shows it (D21).

    1. An employer posts a job in Sendling
    2. Open the job list, the job page (as a guest) or "My jobs" (as the employer)
    3. Expect: the map-pin icon, hidden from screen readers, right before "Sendling";
       the icon's own </svg> closes it, so the "Near me" pin cannot stand in for it
    """
    employer = make_employer("anna@example.com")
    job = make_job(employer, place="sendling")
    args = (job.pk,) if page == "job_detail" else ()

    html = Visitor(employer if who == "employer" else None).get(page, *args).text

    pin_and_district = re.search(
        r"<svg\b[^>]*icon-tabler-map-pin[^>]*>(?:(?!</svg>).)*</svg>\s*(?:<span[^>]*>)?Sendling",
        html,
        re.DOTALL,
    )
    assert pin_and_district, "no pin icon right before the district"
    assert 'aria-hidden="true"' in pin_and_district.group()
