"""Unit tests: postcodes of the job places and find_places() (#41, iteration 3).

Spec: docs/specs/job-places.md (R12, R13, AC13-AC16, decisions D4, D17).
"""

import pytest

from apps.jobs.models import Place
from apps.jobs.places import POSTCODES, TOWNS, find_places

pytestmark = [pytest.mark.story(41)]


# The postcodes (R12, AC13, AC14)


def test_every_district_and_town_has_postcodes():
    """Each district and town has at least one postcode; "outside the city" has none.

    1. Read the keys of POSTCODES
    2. Expect: every place of Place except "outside the city", each with postcodes
    """
    assert set(POSTCODES) == set(Place) - {Place.OUTSIDE_MUNICH}
    assert all(POSTCODES[place] for place in POSTCODES)


def test_postcodes_have_5_digits():
    """Every postcode is 5 digits, as German postcodes are.

    1. Read every postcode in POSTCODES
    2. Expect: 5 digits each
    """
    for place, codes in POSTCODES.items():
        for code in codes:
            assert len(code) == 5 and code.isdigit(), (place, code)


def test_district_postcodes_are_munich_postcodes():
    """A district's postcodes are Munich's: they start with 80 or 81.

    1. Read the postcodes of the 25 districts
    2. Expect: each starts with 80 or 81
    """
    districts = set(POSTCODES) - TOWNS
    for district in districts:
        for code in POSTCODES[district]:
            assert code[:2] in ("80", "81"), (district, code)


def test_a_postcode_shared_by_two_places_leads_to_both():
    """A postcode that crosses a border belongs to both places.

    1. Look up 81369 and 85521
    2. Expect: 81369 in Sendling and Sendling-Westpark; 85521 in Ottobrunn and Hohenbrunn
       (its Riemerling shares it)
    """
    assert "81369" in POSTCODES[Place.SENDLING]
    assert "81369" in POSTCODES[Place.SENDLING_WESTPARK]
    assert "85521" in POSTCODES[Place.OTTOBRUNN]
    assert "85521" in POSTCODES[Place.HOHENBRUNN]


# find_places (R13, AC15, AC16)


def test_every_postcode_finds_its_place():
    """Searching any postcode of a place suggests that place ("Done when" of #41).

    1. For every place and every postcode of it, search the postcode
    2. Expect: the place is among the results, 162 pairs in all
    """
    pairs = [(place, code) for place, codes in POSTCODES.items() for code in codes]

    for place, code in pairs:
        assert place in find_places(code), (place, code)
    assert len(pairs) == 162


@pytest.mark.parametrize("query", ["8136", " 8136 "])
def test_postcode_finds_its_places(query):
    """The start of a postcode finds the places that have it, spaces around it ignored.

    1. Search "8136", then " 8136 " (a phone keyboard may add a space after a word)
    2. Expect: Sendling and Sendling-Westpark, in official order
    """
    assert find_places(query) == [Place.SENDLING, Place.SENDLING_WESTPARK]


@pytest.mark.parametrize("query", ["Gräfelfing", "graefelfing", "GRAFELFING", "gräf"])
def test_case_and_umlauts_do_not_matter(query):
    """A name is found with or without umlauts, in any case (D4).

    1. Search the name written in one of four ways
    2. Expect: Gräfelfing
    """
    assert find_places(query) == [Place.GRAEFELFING]


def test_part_of_a_name_finds_every_place_with_it():
    """A part of a name finds every town that has it, alphabetically.

    1. Search "haching"
    2. Expect: Oberhaching, Unterhaching
    """
    assert find_places("haching") == [Place.OBERHACHING, Place.UNTERHACHING]


def test_districts_come_before_towns():
    """A word in a district and in towns lists the district first, then the towns.

    1. Search "feld"
    2. Expect: Feldmoching-Hasenbergl, then Feldkirchen, Fürstenfeldbruck, Karlsfeld
    """
    assert find_places("feld") == [
        Place.FELDMOCHING_HASENBERGL,
        Place.FELDKIRCHEN,
        Place.FUERSTENFELDBRUCK,
        Place.KARLSFELD,
    ]


@pytest.mark.parametrize("query", ["", "x", " "])
def test_short_query_gives_the_districts(query):
    """With fewer than 2 characters the suggestions are the 25 districts.

    1. Search an empty, a one-letter and a blank query
    2. Expect: the 25 districts in official order
    """
    districts = [p for p in Place if p not in TOWNS and p != Place.OUTSIDE_MUNICH]

    assert find_places(query) == districts


def test_nothing_found():
    """A query that is in no name and no postcode finds nothing.

    1. Search "xyz"
    2. Expect: an empty list
    """
    assert find_places("xyz") == []


def test_outside_the_city_is_never_found():
    """The entry "outside the city" is never found: the suggestions add it themselves.

    1. Search "munich", "outside" and "8"
    2. Expect: "outside the city" in none of the results
    """
    for query in ("munich", "outside", "80"):
        assert Place.OUTSIDE_MUNICH not in find_places(query)
