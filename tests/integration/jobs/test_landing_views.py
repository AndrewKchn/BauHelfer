"""Integration tests: the landing page at / and the job list at /jobs/ (#84).

docs/specs/branding.md, iteration 3: D22 (hero), D23 (texts), D24 (URL names), D25 (job
type links), D26 (redirect), D27 (header icons), D28 (translation block).
The header logo's link to / (D25) is checked in tests/integration/project/test_branding.py.
"""

import re

import pytest
from django.urls import reverse
from django.utils.html import escape

from apps.accounts.models import Skill
from tests.support.factories import make_employer, make_worker
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(84)]


def element(html, opening, closing):
    """The first element that starts with the regex `opening`, up to its `closing` tag."""
    match = re.search(rf"{opening}.*?{closing}", html, re.DOTALL)
    assert match, f"no {opening} on the page"
    return match.group()


def link_with_text(html, text):
    """The href of the first link whose text ends with `text` (inside one <a>…</a>)."""
    for href, content in re.findall(
        r'<a href="([^"]*)"[^>]*>((?:(?!</a>).)*)</a>', html, re.DOTALL
    ):
        if content.strip().endswith(text):
            return href
    raise AssertionError(f"no link with {text!r} on the page")


def landing_html():
    """The landing page as a guest sees it, in English."""
    response = Visitor().get("landing")
    assert response.status_code == 200
    return response.text


def test_guest_gets_the_landing_page():
    """A guest at / gets the landing page, not the job list (D24).

    1. Open / as a guest
    2. Expect: 200, the landing template and the tab title "Construction jobs in Munich"
    """
    response = Visitor().get("landing")

    assert response.status_code == 200
    assert "jobs/landing.html" in [t.name for t in response.templates]
    assert "<title>Construction jobs in Munich · BauHelfer</title>" in response.text


@pytest.mark.parametrize(
    "make_user",
    [make_worker, lambda: make_employer("anna@example.com")],
    ids=["worker", "employer"],
)
def test_logged_in_user_is_sent_to_the_job_list(make_user):
    """A logged-in worker or employer at / goes to the job list (D3, D26).

    1. Log in and open /
    2. Expect: a temporary redirect (302) to /jobs/
    """
    response = Visitor(make_user()).get("landing")

    assert response.status_code == 302
    assert response["Location"] == "/jobs/"


@pytest.mark.parametrize("logged_in", [False, True], ids=["guest", "worker"])
def test_job_list_is_at_jobs(logged_in):
    """The job list answers at /jobs/ for a guest and for a worker (D24).

    1. Open /jobs/, as a guest or as a worker
    2. Expect: 200 and the job list template
    """
    visitor = Visitor(make_worker()) if logged_in else Visitor()

    response = visitor.client.get("/jobs/")

    assert response.status_code == 200
    assert "jobs/job_list.html" in [t.name for t in response.templates]


def test_hero_image_is_decorative_and_loads_first():
    """The hero is the WebP photo, decorative, loaded first (D22).

    1. Open the landing page as a guest
    2. Expect: an <img> of hero.webp with alt="" and fetchpriority="high"
    """
    img = element(landing_html(), r"<img\b[^>]*hero\.webp", ">")

    assert 'alt=""' in img
    assert 'fetchpriority="high"' in img


def test_hero_buttons_lead_to_jobs_and_registration():
    """The hero's "Find a job" opens the job list, "Post a job" registration (D23).

    1. Open the landing page as a guest
    2. Expect: the "Find a job" button links to /jobs/ and "Post a job" to registration
    """
    html = landing_html()

    assert link_with_text(html, "Find a job") == "/jobs/"
    assert link_with_text(html, "Post a job") == reverse("register")


def test_closing_card_links_to_registration():
    """The closing card ends with a "Register" button to registration (D23).

    1. Open the landing page as a guest
    2. Expect: after "Ready to start?" a link to registration with "Register"
    """
    html = landing_html()
    close = html[html.index("Ready to start?") :]

    assert re.search(
        rf'<a href="{reverse("register")}"[^>]*>.*?icon-tabler-user-plus.*?Register</a>',
        close,
        re.DOTALL,
    )


def test_how_it_works_has_three_steps_with_icons():
    """Three steps under "How it works", each with its icon (D23, D28).

    1. Open the landing page as a guest
    2. Expect: the steps "Find a job", "Apply", "Get accepted" in order, each after its
       icon (search, send, circle-check); step 2 no longer repeats the translation
    """
    html = landing_html()
    steps = element(html, r"<ol\b", "</ol>")

    positions = [
        steps.index(text)
        for text in (
            "icon-tabler-search",
            "1. Find a job",
            "icon-tabler-send",
            "2. Apply",
            "icon-tabler-circle-check",
            "3. Get accepted",
        )
    ]
    assert positions == sorted(positions)
    assert "Say how many workers you bring.</p>" in steps


def test_translation_block_comes_before_how_it_works():
    """The page says that jobs and chats are translated (D28).

    1. Open the landing page as a guest
    2. Expect: "Speak your language" with the language icon and its text, before
       "How it works"
    """
    html = landing_html()
    block = element(
        html, r"<section\b[^>]*>\s*<svg[^>]*icon-tabler-language", "</section>"
    )

    assert "Speak your language" in block
    assert "BauHelfer translates the job and the chat for the other side." in block
    assert html.index("Speak your language") < html.index("How it works")


def test_ten_job_types_link_to_the_filtered_list():
    """Each of the 10 job types links to the job list filtered by it, with its icon (D25).

    1. Open the landing page as a guest
    2. Expect: one link to /jobs/?job_type=<type> per job type, holding an icon and the
       type's name
    """
    html = landing_html()

    links = re.findall(r'<a href="/jobs/\?job_type=(\w+)".*?</a>', html, re.DOTALL)
    assert links == list(Skill.values)
    for value, label in Skill.choices:
        link = element(html, rf'<a href="/jobs/\?job_type={value}"', "</a>")
        assert "icon-tabler-" in link
        assert escape(str(label)) in link


def test_header_icons_hide_on_narrow_phones():
    """The "Log in" and "Register" icons show only from 400 px (D27).

    1. Open the landing page as a guest
    2. Expect: both header icons are hidden by default and shown from 400 px
    """
    html = landing_html()

    for path, name in ((reverse("login"), "login"), (reverse("register"), "user-plus")):
        button = element(html, rf'<a href="{path}" class="btn btn-\w+ btn-sm', "</a>")
        icon = element(button, rf"<svg\b[^>]*icon-tabler-{name}\b", ">")
        assert re.search(r'class="[^"]*\bhidden\b[^"]*min-\[400px\]:block', icon)
