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


@pytest.mark.parametrize("label", LABELS)
def test_app_has_no_tests_folder(label):
    """An app's tests are not inside the app: apps/ holds only the code that runs.

    1. Look for apps/<label>/tests/
    2. Expect: it does not exist
    """
    assert not (settings.BASE_DIR / "apps" / label / "tests").exists()


@pytest.mark.parametrize("level", ["unit", "integration"])
@pytest.mark.parametrize("folder", [*LABELS, "project"])
def test_tests_are_grouped_by_level_then_app(level, folder):
    """Tests sit in tests/<level>/<app>/, and checks of no app in tests/<level>/project/.

    1. Look for the folder, e.g. tests/unit/jobs/
    2. Expect: it holds at least one test file
    """
    assert list((settings.BASE_DIR / "tests" / level / folder).glob("test_*.py"))


def test_no_test_file_imports_from_another_test_file():
    """Shared test data comes from tests/support/, never from another test file.

    A test file that imports from another one depends on it: moving, renaming or
    splitting the other file breaks it, and the helper is hard to find.

    1. Read every Python file under tests/
    2. Expect: none has `from … test_… import` or `import … test_…`
    3. Expect: no string names a test module either, like "….test_x.FailingBackend"
    """
    pattern = re.compile(
        r"^\s*(from|import)\s+[\w.]*\btest_\w*|[\"'][\w.]*\.test_\w+\.", re.MULTILINE
    )

    offenders = [
        str(path.relative_to(settings.BASE_DIR))
        for path in (settings.BASE_DIR / "tests").rglob("*.py")
        if pattern.search(path.read_text())
    ]

    assert offenders == []
