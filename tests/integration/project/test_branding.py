"""Integration tests: the logo as favicon and in the header, the login illustration (#84, docs/specs/branding.md)."""

import re

import pytest
from django.templatetags.static import static
from django.urls import reverse

from tests.support.static_files import get_static_file
from tests.support.visitor import Visitor

pytestmark = [pytest.mark.django_db, pytest.mark.story(84)]

LOGO = "img/logo.svg"


def test_every_page_links_the_logo_as_favicon():
    """The browser tab shows the helmet, and no more 404 for /favicon.ico (D10).

    1. Open the home page (base.html, so every page)
    2. Expect: <link rel="icon"> of type SVG pointing to the logo
    """
    response = Visitor().get("home")

    links = re.findall(r"<link\b[^>]*>", response.text)
    icon = [link for link in links if 'rel="icon"' in link]
    assert len(icon) == 1
    assert 'type="image/svg+xml"' in icon[0]
    assert f'href="{static(LOGO)}"' in icon[0]


def test_logo_file_is_served_as_svg(client):
    """The server delivers the logo, so the favicon and the header image load.

    1. Download the logo like a browser does
    2. Expect: status 200, an SVG
    """
    response, content = get_static_file(client, LOGO)

    assert response.status_code == 200
    assert b"<svg" in content


def test_header_shows_the_logo_in_the_home_link():
    """The header link to the home page is the logo and the word "BauHelfer" (D9).

    1. Open the home page
    2. Expect: in the header, one link to the home page with the logo (empty alt, as
       the word next to it names the link) and the word "BauHelfer"
    """
    response = Visitor().get("home")

    header = re.search(r"<header\b.*?</header>", response.text, re.DOTALL).group()
    home = re.search(
        rf'<a href="{reverse("landing")}"[^>]*>(.*?)</a>', header, re.DOTALL
    )
    assert home, "no link to the home page in the header"
    image = re.search(r"<img\b[^>]*>", home.group(1))
    assert image, "no logo image in the home link"
    assert f'src="{static(LOGO)}"' in image.group()
    assert 'alt=""' in image.group()
    assert re.sub(r"<[^>]+>|\s", "", home.group(1)) == "BauHelfer"


def test_header_word_has_helfer_in_the_accent_colour():
    """The word reads "Bau" in the text colour and "Helfer" in the accent, like the helmet (D13).

    1. Open the home page
    2. Expect: in the home link, "Bau" and "Helfer" each in its own element (two lines,
       D35, #193), "Helfer" with the theme class text-accent and "Bau" without it
    """
    response = Visitor().get("home")

    header = re.search(r"<header\b.*?</header>", response.text, re.DOTALL).group()
    home = re.search(
        rf'<a href="{reverse("landing")}"[^>]*>(.*?)</a>', header, re.DOTALL
    ).group(1)
    assert re.search(r'<span>Bau</span><span class="text-accent">Helfer</span>', home)


def test_login_page_shows_the_worker_illustration():
    """The login page shows the worker with a shovel above the form, hidden from screen readers (D14).

    1. Open the login page as a guest
    2. Expect: before the heading "Log in", an inline SVG with aria-hidden="true",
       coloured only by theme classes (no hex colour)
    """
    response = Visitor().get("login")

    page = response.text
    svg = re.search(r"<svg\b[^>]*>.*?</svg>", page[page.index("<main") :], re.DOTALL)
    assert svg, "no illustration on the login page"
    assert 'aria-hidden="true"' in svg.group()
    assert "fill-accent" in svg.group()
    assert not re.search(r"#[0-9a-fA-F]{6}\b", svg.group())
    assert page.index(svg.group()) < page.index("<h1")
