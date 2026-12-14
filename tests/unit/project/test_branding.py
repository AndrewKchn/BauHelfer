"""Unit tests: the logo file, the colour rule and the image sizes of docs/specs/branding.md (#84).

Read straight from the files, no server: the logo's SVG (D8), every colour a template or
our JavaScript names (D11) and the size of every file in static/img/ (D29).
"""

import re
from xml.etree import ElementTree

import pytest
from django.conf import settings

from apps.jobs.views import MyApplicationsView, MyJobsView

pytestmark = [pytest.mark.story(84)]

IMAGES = settings.BASE_DIR / "static" / "img"
LOGO = IMAGES / "logo.svg"
# D29: the limit the hero photo has (D22); a heavier image would slow a phone down.
MAX_IMAGE_BYTES = 200 * 1024
SVG_NAMESPACE = "{http://www.w3.org/2000/svg}"

# D11, rule 1: our own front-end files; downloaded ones (htmx, Leaflet) are not ours.
OUR_FRONT_END_FILES = [
    *sorted((settings.BASE_DIR / "templates").rglob("*.html")),
    settings.BASE_DIR / "static" / "js" / "place_search.js",
]
# #fff or #2563eb. Digits only (#171) is an issue number in a comment, not a colour.
HEX_COLOUR = re.compile(r"#(?:[0-9a-fA-F]{3}){1,2}\b")
# Tailwind's own palette (bg-red-500, text-white): it does not change with our theme.
TAILWIND_PALETTE = re.compile(
    r"\b(?:bg|text|border|ring|outline|fill|stroke|from|via|to|divide|decoration|shadow)-"
    r"(?:(?:slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal"
    r"|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-\d{2,3}|white|black)\b"
)
# D11, rule 3: the five status colours, one meaning each.
STATUS_COLOURS = {
    "badge-success",
    "badge-warning",
    "badge-error",
    "badge-info",
    "badge-secondary",
}


def test_logo_is_an_svg_that_scales():
    """The logo is an SVG with a viewBox, so it is sharp at 16 px and at 28 px.

    1. Read static/img/logo.svg as XML
    2. Expect: the root element is <svg> with a viewBox
    """
    root = ElementTree.parse(LOGO).getroot()

    assert root.tag == f"{SVG_NAMESPACE}svg"
    assert root.get("viewBox")


@pytest.mark.story(193)
def test_logo_mark_is_the_hard_hat_alone():
    """The logo's mark is one shape, the hard hat, without the sledgehammers (D32).

    1. Read static/img/logo.svg as XML and take its paths
    2. Expect: one path with one outer contour (one absolute "M"; the brim's
       opening inside it is a relative "m")
    """
    paths = ElementTree.parse(LOGO).getroot().iter(f"{SVG_NAMESPACE}path")
    outlines = [path.get("d") for path in paths]

    assert len(outlines) == 1, f"{len(outlines)} paths"
    assert outlines[0].count("M") == 1


def test_front_end_names_no_colour_outside_the_theme():
    """Templates and our JavaScript use theme colours only, so dark mode changes them.

    1. Read every template and static/js/place_search.js
    2. Expect: no #hex colour and no Tailwind palette class (bg-red-500, text-white)
    """
    found = []
    for path in OUR_FRONT_END_FILES:
        text = path.read_text()
        hex_colours = [m for m in HEX_COLOUR.findall(text) if not m[1:].isdigit()]
        for colour in hex_colours + TAILWIND_PALETTE.findall(text):
            found.append(f"{path.relative_to(settings.BASE_DIR)}: {colour}")

    assert OUR_FRONT_END_FILES, "no front-end files found"
    assert found == []


@pytest.mark.parametrize(
    "view", [MyJobsView, MyApplicationsView], ids=["my-jobs", "my-applications"]
)
def test_status_tabs_use_status_colours_only(view):
    """Every status tab is in one of the five status colours (D11, rule 3).

    1. Take the tabs of "My jobs" and "My applications"
    2. Expect: each colour is success, warning, error, info or secondary
    """
    colours = {colour for _status, colour in view.tabs}

    assert colours <= STATUS_COLOURS, colours - STATUS_COLOURS


def test_no_image_in_static_is_over_200_kb():
    """No file in static/img/ is larger than 200 KB (D29).

    1. List every file in static/img/
    2. Expect: none is larger than 200 KB; the message names the heavy ones
    """
    files = [path for path in IMAGES.rglob("*") if path.is_file()]
    assert files, "static/img/ is empty"

    heavy = [
        f"{path.relative_to(IMAGES)}: {path.stat().st_size // 1024} KB"
        for path in files
        if path.stat().st_size > MAX_IMAGE_BYTES
    ]
    assert heavy == []
