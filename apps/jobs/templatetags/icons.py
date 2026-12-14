"""Template tags for the Tabler icons in templates/icons/ (#84, docs/specs/branding.md D15, D16).

    {% load icons %}
    {% icon "map-pin" class="size-4" %}
    {% job_type_icon job.job_type class="size-5" %}

The files are Tabler's, never edited (D18); the tag adds what our page needs.
"""

import re

from django import template
from django.template.loader import get_template
from django.utils.safestring import mark_safe

from apps.accounts.models import Skill

register = template.Library()

# One place for "job type → icon" (D16), so no template repeats it. Drywall: D6.
JOB_TYPE_ICONS = {
    Skill.DEMOLITION: "hammer",
    Skill.DEBRIS_CLEARING: "trash",
    Skill.CARRYING: "package",
    Skill.EARTHWORKS: "shovel",
    Skill.SITE_CLEANING: "brush",
    Skill.SCAFFOLDING: "ladder",
    Skill.MASONRY: "wall",
    Skill.DRYWALL: "layers-subtract",
    Skill.PLASTERING: "trowel",
    Skill.PAINTING: "paint",
}

# Tabler's fixed size: without it the class (size-4, size-5) decides.
FIXED_SIZE = re.compile(r'\s+(?:width|height)="\d+"')


@register.simple_tag
def icon(name, **attrs):
    """The icon's SVG, hidden from screen readers, sized by `class` (D15).

    `class` comes in **attrs, as it is a Python keyword. A wrong name raises
    TemplateDoesNotExist: an error in development and in the tests, never an empty spot.
    """
    svg = get_template(f"icons/{name}.svg").template.source
    opening, rest = svg.split(">", 1)
    opening = FIXED_SIZE.sub("", opening)
    opening = opening.replace('class="', f'class="{attrs.get("class", "")} ', 1)
    # The text next to the icon says what it means; the icon itself is decoration.
    opening += ' aria-hidden="true" focusable="false"'
    # Safe: our own copied files and a class from our templates, never user input.
    return mark_safe(opening + ">" + rest)


@register.simple_tag
def job_type_icon(job_type, **attrs):
    """The icon of a job type (a Skill value), via JOB_TYPE_ICONS (D16)."""
    return icon(JOB_TYPE_ICONS[job_type], **attrs)
