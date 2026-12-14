"""Unit tests: the Tabler icons and the template tags that put them into a page (#84).

docs/specs/branding.md, iteration 2: the copied files (D18), the job type → icon mapping
(D16) and the `{% icon %}` tag (D15). Rendered from a template string, no server.
"""

import re

import pytest
from django.conf import settings
from django.template import Context, Template, TemplateDoesNotExist

from apps.accounts.models import Skill
from apps.jobs.templatetags.icons import JOB_TYPE_ICONS

pytestmark = [pytest.mark.story(84)]

ICONS = settings.BASE_DIR / "templates" / "icons"


def render(text, **context):
    return Template("{% load icons %}" + text).render(Context(context))


@pytest.mark.parametrize("job_type", Skill.values)
def test_every_job_type_has_an_icon_file(job_type):
    """A new job type cannot appear on a card without an icon (D16).

    1. Look up the job type in JOB_TYPE_ICONS
    2. Expect: an icon name whose file is in templates/icons/
    """
    assert job_type in JOB_TYPE_ICONS, f"no icon for {job_type}"
    assert (ICONS / f"{JOB_TYPE_ICONS[job_type]}.svg").is_file()


def test_icon_files_are_tablers_with_its_licence():
    """Only Tabler's own files, next to their MIT licence (D18).

    1. Read every .svg in templates/icons/ and the LICENSE there
    2. Expect: each icon carries Tabler's class icon-tabler-<its name>; the licence is MIT,
       by Paweł Kuna (Tabler's author)
    """
    files = sorted(ICONS.glob("*.svg"))
    assert files, "no icons copied"
    for file in files:
        assert f"icon-tabler-{file.stem}" in file.read_text(), file.name
    licence = (ICONS / "LICENSE").read_text()
    assert "MIT License" in licence
    assert "Paweł Kuna" in licence


def test_icon_tag_hides_the_icon_and_sizes_it_by_class():
    """The tag makes the copied file fit our page (D15).

    1. Render {% icon "map-pin" class="size-4" %}
    2. Expect: one <svg>, hidden from screen readers, with the class, without the file's
       fixed width and height, drawn in the text colour
    """
    html = render('{% icon "map-pin" class="size-4" %}')

    svg = re.search(r"<svg\b[^>]*>", html).group()
    assert html.count("<svg") == 1
    assert 'aria-hidden="true"' in svg
    assert re.search(r'class="[^"]*\bsize-4\b', svg)
    assert not re.search(r"(?<![\w-])(?:width|height)=", svg)  # stroke-width stays
    assert 'stroke="currentColor"' in svg
    assert "icon-tabler-map-pin" in html


def test_job_type_icon_tag_shows_the_mapped_icon():
    """A job card names its job type, the tag finds the icon (D16).

    1. Render {% job_type_icon job_type %} for drywall
    2. Expect: the layers-subtract icon (D6)
    """
    html = render('{% job_type_icon job_type class="size-5" %}', job_type=Skill.DRYWALL)

    assert "icon-tabler-layers-subtract" in html
    assert 'aria-hidden="true"' in html


def test_icon_tag_with_an_unknown_name_fails_loudly():
    """A typo in an icon name is an error, not an empty spot on the page (D15).

    1. Render {% icon "no-such-icon" %}
    2. Expect: TemplateDoesNotExist
    """
    with pytest.raises(TemplateDoesNotExist):
        render('{% icon "no-such-icon" %}')
