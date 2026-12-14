"""Unit tests: the "No photo" placeholder shows the logo's mark (#84).

docs/specs/branding.md D20: the mark of `logo.svg` (the hard hat alone since #193, D33), in
one theme colour, replaces the hard hat drawn in #64. Rendered from the template, no server.
"""

import re

import pytest
from django.conf import settings
from django.template.loader import render_to_string

pytestmark = [pytest.mark.story(84)]

LOGO = settings.BASE_DIR / "static" / "img" / "logo.svg"


def test_placeholder_shows_the_logo_mark_in_the_text_colour():
    """The placeholder draws the logo's mark, pale in the theme's text colour.

    1. Take the outline layer of logo.svg (its first path: alone the whole mark)
    2. Render jobs/_photo_placeholder.html
    3. Expect: an svg with aria-hidden="true" and fill-current holding that path,
       "No photo" under it, and no hand-drawn hard hat of #64 (its dome path)
    """
    mark = re.search(r'<path d="([^"]+)"', LOGO.read_text()).group(1)

    html = render_to_string("jobs/_photo_placeholder.html")

    svg = re.search(r"<svg\b[^>]*>.*?</svg>", html, re.DOTALL)
    assert svg, "no svg in the placeholder"
    opening = svg.group(0).split(">", 1)[0]
    assert 'aria-hidden="true"' in opening
    assert "fill-current" in opening
    assert mark in svg.group(0)
    assert "No photo" in html
    assert "M4 15a8 8 0 0 1 16 0" not in html


@pytest.mark.story(193)
def test_placeholder_mark_is_the_hard_hat_alone():
    """The placeholder's mark has no sledgehammers either (D33).

    1. Render jobs/_photo_placeholder.html
    2. Expect: one path in its svg, with one outer contour (one absolute "M")
    """
    html = render_to_string("jobs/_photo_placeholder.html")

    outlines = re.findall(r'<path\b[^>]*\bd="([^"]+)"', html)

    assert len(outlines) == 1, f"{len(outlines)} paths"
    assert outlines[0].count("M") == 1
