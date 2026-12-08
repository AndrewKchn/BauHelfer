"""Unit tests: the Django apps live in apps/, and what points at them still finds them (#172).

An app is named by its full module path (apps.jobs) but keeps its short label (jobs): the
label names its tables and migrations, so moving the folder leaves the database unchanged.
"""

import glob
import re

import pytest
from django.apps import apps
from django.conf import settings
from django.contrib.auth import get_user_model

pytestmark = [pytest.mark.story(172)]

LABELS = ["accounts", "jobs", "chat", "reviews", "translations"]
INPUT_CSS = settings.BASE_DIR / "tailwind" / "input.css"


@pytest.mark.parametrize("label", LABELS)
def test_app_lives_in_the_apps_folder_under_its_old_label(label):
    """Every app of ours is the package apps.<label> and keeps its short label.

    1. Look up the app by its label, e.g. "jobs"
    2. Expect: its module path is "apps.jobs"
    """
    assert apps.get_app_config(label).name == f"apps.{label}"


def test_user_table_keeps_its_name():
    """The live database's tables keep their names: they come from the label, not the path.

    1. Read the table name of the user model
    2. Expect: "accounts_user", as before the move
    """
    assert get_user_model()._meta.db_table == "accounts_user"


@pytest.mark.parametrize("label", LABELS)
def test_repo_root_has_no_app_folder(label):
    """The repo root no longer holds app folders: they are all in apps/.

    1. Look for the folder <label>/ in the repo root
    2. Expect: it does not exist
    """
    assert not (settings.BASE_DIR / label).exists()


def test_every_tailwind_source_finds_a_file():
    """Every @source path in input.css matches something, so no class is lost silently.

    Tailwind gives no error for a path that matches nothing: the classes used there are
    simply left out of app.css.

    1. Read the @source paths from tailwind/input.css (not @source inline(…))
    2. Expect: each path, taken from the tailwind/ folder, matches a file or folder
    """
    sources = re.findall(r'^@source "([^"]+)"', INPUT_CSS.read_text(), re.MULTILINE)

    dead = [s for s in sources if not glob.glob(str(INPUT_CSS.parent / s))]

    assert sources
    assert dead == []
