"""Unit tests: turning a test's story number and docstring into Allure labels (#89)."""

import json

import pytest
from django.conf import settings

from tests.support.story_labels import (
    STORIES_FILE,
    folder_level,
    labels_for,
    level_of,
    load_stories,
    split_docstring,
)

pytestmark = pytest.mark.story(89)

STORIES = {
    9: {
        "title": "Registration, login, logout, password reset",
        "milestone": "M2 · Accounts & Profiles",
    }
}


def test_split_docstring_into_title_and_steps():
    """The first line becomes the title, the rest becomes the description.

    1. Take a docstring with a short line, an empty line and numbered steps
    2. Expect: the title is the short line, the description holds only the steps
    """
    doc = """Wrong password: the user sees an error.

    1. An account exists
    2. Expect: an error box
    """

    title, description = split_docstring(doc)

    assert title == "Wrong password: the user sees an error."
    assert description == "1. An account exists\n2. Expect: an error box"


def test_split_docstring_with_only_a_title():
    """A one-line docstring gives a title and no description.

    1. Take a docstring with one line
    2. Expect: that line as the title, an empty description
    """
    assert split_docstring("Signup stores the email in lowercase.") == (
        "Signup stores the email in lowercase.",
        "",
    )


@pytest.mark.parametrize("doc", [None, "", "   \n  "])
def test_split_docstring_without_text(doc):
    """No docstring means no title: the hook reports it as a problem.

    1. Take a missing, empty or blank docstring
    2. Expect: an empty title and an empty description
    """
    assert split_docstring(doc) == ("", "")


def test_load_stories_from_gh_issue_list_output(tmp_path):
    """Reads the file that `gh issue list --json number,title,milestone` writes.

    1. Write a file in the format of the gh command
    2. Expect: a dict by issue number with title and milestone
    """
    path = tmp_path / "stories.json"
    path.write_text(
        json.dumps(
            [
                {
                    "number": 9,
                    "title": "Registration, login, logout, password reset",
                    "milestone": {"title": "M2 · Accounts & Profiles"},
                },
                {"number": 52, "title": "Real crews", "milestone": None},
            ]
        )
    )

    stories = load_stories(path)

    assert stories[9] == STORIES[9]
    assert stories[52] == {"title": "Real crews", "milestone": ""}


def test_load_stories_without_the_file_gives_nothing(tmp_path):
    """A local run without `gh` has no stories.json; tests must still run.

    1. Point to a file that does not exist
    2. Expect: an empty dict, no error
    """
    assert load_stories(tmp_path / "missing.json") == {}


def test_labels_for_a_known_story():
    """A known story gets its title and its milestone as the epic.

    1. Ask for the labels of story 9
    2. Expect: story "#9 <title>", epic = milestone
    3. Expect: a link to the GitHub issue named "#9"
    """
    labels = labels_for(9, STORIES)

    assert labels["story"] == "#9 Registration, login, logout, password reset"
    assert labels["epic"] == "M2 · Accounts & Profiles"
    assert labels["issue_url"] == "https://github.com/AndrewKchn/BauHelfer/issues/9"
    assert labels["issue_name"] == "#9"


def test_labels_for_an_unknown_story_fall_back_to_the_number():
    """Without data from GitHub the report still groups by "#N".

    1. Ask for the labels of a story that is not in the data
    2. Expect: story "#77", no epic, the issue link still works
    """
    labels = labels_for(77, STORIES)

    assert labels["story"] == "#77"
    assert labels["epic"] == ""
    assert labels["issue_url"] == "https://github.com/AndrewKchn/BauHelfer/issues/77"


@pytest.mark.parametrize(
    ("module_doc", "level"),
    [
        ("Unit tests: the registration form (#9).", "Unit"),
        (
            "Integration tests: account pages through the test client (#9).",
            "Integration",
        ),
        ("E2E tests: signup in a real browser (#14).", "E2E"),
    ],
)
def test_level_comes_from_the_file_docstring(module_doc, level):
    """The test level (Unit, Integration, E2E) is the first word of the file docstring.

    1. Take a file docstring that starts with "Unit tests:", "E2E tests:" and so on
    2. Expect: the level Unit, Integration or E2E
    """
    assert level_of(module_doc) == level


@pytest.mark.parametrize(
    "module_doc", [None, "", "Checks the settings (#5).", "Unit tests for the form."]
)
def test_file_docstring_without_a_level(module_doc):
    """A file docstring that does not start with "<Level> tests:" gives no level.

    1. Take a missing docstring, one without a level, or one without the colon
    2. Expect: an empty level, which the hook reports as a problem
    """
    assert level_of(module_doc) == ""


@pytest.mark.story(172)
@pytest.mark.parametrize(
    ("path", "level"),
    [
        ("/repo/tests/unit/jobs/test_models.py", "Unit"),
        ("/repo/tests/integration/chat/test_views.py", "Integration"),
        ("/repo/tests/e2e/test_job_flows.py", "E2E"),
        ("/repo/tests/unit/project/test_theme.py", "Unit"),
        ("/home/e2e/repo/tests/unit/jobs/test_models.py", "Unit"),  # not the e2e above
    ],
)
def test_level_comes_from_the_folder(path, level):
    """The folder under tests/ names the level a file in it must have (#172).

    1. Take the path of a test file under tests/unit/, tests/integration/ or tests/e2e/,
       also one with a folder named like a level higher up
    2. Expect: the level of the folder right under tests/
    """
    assert folder_level(path) == level


@pytest.mark.story(172)
@pytest.mark.parametrize(
    "path",
    ["/tmp/pytest-of-me/pytest-1/test_x0/test_sample.py", "/repo/tests/test_x.py"],
)
def test_file_outside_the_level_folders_has_no_folder_level(path):
    """A file that is not under a level folder gives no folder level, so it is not compared.

    1. Take a file pytester writes in a temporary folder, or one in tests/ itself
    2. Expect: an empty folder level
    """
    assert folder_level(path) == ""


@pytest.mark.story(172)
def test_stories_file_is_read_from_the_repo_root():
    """The plugin looks for stories.json where CI writes it: in the repo root (#172).

    The plugin lives in tests/support/; a path counted from its own folder broke once.

    1. Read the path the plugin reads the GitHub data from
    2. Expect: stories.json in the repo root
    """
    assert STORIES_FILE == settings.BASE_DIR / "stories.json"
