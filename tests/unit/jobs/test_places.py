"""Unit tests: the job places, their centres and Job.map_point (#41, iterations 1-2).

Spec: docs/specs/job-places.md (R1-R11, AC1-AC10, decisions D1-D13).
"""

import pytest

from apps.jobs.forms import JobFilterForm, JobForm
from apps.jobs.models import Job, Place
from apps.jobs.places import CENTRES, TOWNS
from tests.support.factories import make_employer, make_job

pytestmark = [pytest.mark.story(41)]

# Munich's bounding box, a little wider than the city limits (AC2).
MUNICH_LATITUDE = (48.06, 48.25)
MUNICH_LONGITUDE = (11.36, 11.73)
# The Munich region's bounding box, for the towns around the city (AC7).
REGION_LATITUDE = (47.9, 48.5)
REGION_LONGITUDE = (10.8, 12.0)

# The 25 Stadtbezirke in official order (#11).
DISTRICTS = [
    "altstadt_lehel",
    "ludwigsvorstadt_isarvorstadt",
    "maxvorstadt",
    "schwabing_west",
    "au_haidhausen",
    "sendling",
    "sendling_westpark",
    "schwanthalerhoehe",
    "neuhausen_nymphenburg",
    "moosach",
    "milbertshofen_am_hart",
    "schwabing_freimann",
    "bogenhausen",
    "berg_am_laim",
    "trudering_riem",
    "ramersdorf_perlach",
    "obergiesing_fasangarten",
    "untergiesing_harlaching",
    "thalkirchen_obersendling_forstenried_fuerstenried_solln",
    "hadern",
    "pasing_obermenzing",
    "aubing_lochhausen_langwied",
    "allach_untermenzing",
    "feldmoching_hasenbergl",
    "laim",
]

# The 44 towns of D10, alphabetically, umlauts sorted as their base letter (Gräfelfing
# before Grasbrunn, Hohenbrunn before Höhenkirchen).
TOWN_VALUES = [
    "aschheim",
    "aying",
    "baierbrunn",
    "brunnthal",
    "dachau",
    "ebersberg",
    "erding",
    "feldkirchen",
    "freising",
    "fuerstenfeldbruck",
    "garching_bei_muenchen",
    "gauting",
    "germering",
    "graefelfing",
    "grasbrunn",
    "gruenwald",
    "haar",
    "hohenbrunn",
    "hoehenkirchen_siegertsbrunn",
    "ismaning",
    "karlsfeld",
    "kirchheim_bei_muenchen",
    "landsberg_am_lech",
    "moosburg",
    "neubiberg",
    "neufahrn_bei_freising",
    "neuried",
    "oberhaching",
    "oberschleissheim",
    "olching",
    "ottobrunn",
    "planegg",
    "puchheim",
    "pullach_im_isartal",
    "putzbrunn",
    "sauerlach",
    "schaeftlarn",
    "starnberg",
    "strasslach_dingharting",
    "taufkirchen",
    "unterfoehring",
    "unterhaching",
    "unterschleissheim",
    "vaterstetten",
]


# The list of places (R6, AC6, AC7)


def test_place_list():
    """The places are the 25 districts, then the 44 towns, then "outside the city".

    1. Read the values of Place
    2. Expect: the districts in official order, the towns alphabetically, "outside_munich"
       last: 70 entries
    """
    assert Place.values == [*DISTRICTS, *TOWN_VALUES, "outside_munich"]


def test_town_labels_are_their_names():
    """A town's label is its name with umlauts and ß, not its value.

    1. Read the labels of three towns
    2. Expect: "Ottobrunn", "Gräfelfing", "Unterschleißheim"
    """
    assert Place.OTTOBRUNN.label == "Ottobrunn"
    assert Place.GRAEFELFING.label == "Gräfelfing"
    assert Place.UNTERSCHLEISSHEIM.label == "Unterschleißheim"


def test_towns_are_the_44_towns():
    """TOWNS holds exactly the towns, no district and not "outside the city".

    1. Read TOWNS
    2. Expect: the 44 town values
    """
    assert set(TOWNS) == set(TOWN_VALUES)


# The centres (R1, R2, R7, AC1-AC3, AC7)


def test_every_place_but_outside_has_a_centre():
    """Each district and each town has a centre, and nothing else has one.

    1. Read the keys of CENTRES
    2. Expect: every place of Place except "outside the city"
    """
    assert set(CENTRES) == set(Place) - {Place.OUTSIDE_MUNICH}


def test_outside_the_city_has_no_centre():
    """The entry "outside the city" is a whole region, so it has no centre (D5).

    1. Look up "outside the city" in CENTRES
    2. Expect: not there
    """
    assert Place.OUTSIDE_MUNICH not in CENTRES


def test_district_centres_lie_inside_munich():
    """Every district's centre lies inside Munich's bounding box.

    1. Read the centres of the 25 districts
    2. Expect: latitude 48.06-48.25 and longitude 11.36-11.73, none swapped
    """
    for district in DISTRICTS:
        latitude, longitude = CENTRES[district]
        assert MUNICH_LATITUDE[0] < latitude < MUNICH_LATITUDE[1], district
        assert MUNICH_LONGITUDE[0] < longitude < MUNICH_LONGITUDE[1], district


def test_town_centres_lie_inside_the_region():
    """Every town's centre lies inside the Munich region's bounding box.

    1. Read the centres of the 44 towns
    2. Expect: latitude 47.9-48.5 and longitude 10.8-12.0, none swapped
    """
    for town in TOWN_VALUES:
        latitude, longitude = CENTRES[town]
        assert REGION_LATITUDE[0] < latitude < REGION_LATITUDE[1], town
        assert REGION_LONGITUDE[0] < longitude < REGION_LONGITUDE[1], town


def test_no_two_places_share_a_centre():
    """Each place has its own centre: no copied line.

    1. Collect the centres of all places
    2. Expect: 69 different points
    """
    assert len(set(CENTRES.values())) == len(CENTRES) == 69


# Job.map_point (R3, AC4, AC8)


def test_map_point_is_the_district_centre():
    """A job in Sendling stands at Sendling's centre.

    1. Make an unsaved job in Sendling
    2. Expect: map_point is 48.115 / 11.547, Sendling's centroid in OpenStreetMap
    """
    job = Job(place=Place.SENDLING)

    assert job.map_point == (48.115, 11.547)


@pytest.mark.django_db
def test_job_in_a_town_is_valid_and_stands_at_its_centre():
    """A job in Ottobrunn passes the model's checks and stands at Ottobrunn's centre.

    1. Save a job in Ottobrunn
    2. Run full_clean()
    3. Expect: no error; map_point is 48.064 / 11.664, Ottobrunn's centroid in OpenStreetMap
    """
    job = make_job(make_employer("e@example.com"), place="ottobrunn")

    job.full_clean()

    assert job.map_point == (48.064, 11.664)


def test_map_point_outside_the_city_is_none():
    """A job outside the city has no point on the map (D5).

    1. Make an unsaved job "outside the city"
    2. Expect: map_point is None
    """
    job = Job(place=Place.OUTSIDE_MUNICH)

    assert job.map_point is None


@pytest.mark.django_db
def test_map_point_asks_no_query(django_assert_num_queries):
    """The point comes from the place alone: no database query (R3).

    1. Save a job in Laim and load it again
    2. Read map_point
    3. Expect: no query, Laim's centre
    """
    job = Job.objects.get(pk=make_job(make_employer("e@example.com"), place="laim").pk)

    with django_assert_num_queries(0):
        point = job.map_point

    assert point == CENTRES[Place.LAIM]


# Fields (R4, AC5)


def test_job_has_no_coordinate_fields():
    """The always-empty latitude / longitude fields are gone (D7).

    1. Read the names of Job's fields
    2. Expect: neither latitude nor longitude
    """
    names = {field.name for field in Job._meta.get_fields()}

    assert "latitude" not in names
    assert "longitude" not in names


# The job form (R8, R11, AC10)


def test_job_form_groups_the_places():
    """The form's location list has the groups "Munich" and "Around Munich".

    1. Read the choices of the job form's place field
    2. Expect: the empty choice; "Munich" with the 25 districts; "Around Munich" with the
       44 towns; "Another place outside the city" last, outside any group (not "Munich
       area", which reads like the towns' group, D11); label "Location"
    """
    field = JobForm().fields["place"]
    empty, (munich, districts), (around, towns), outside = field.choices

    assert empty[0] == ""
    assert str(munich) == "Munich"
    assert [value for value, _ in districts] == DISTRICTS
    assert str(around) == "Around Munich"
    assert [value for value, _ in towns] == TOWN_VALUES
    assert (outside[0], str(outside[1])) == (
        "outside_munich",
        "Another place outside the city",
    )
    assert str(field.label) == "Location"


# The job list filter (R9, R11, AC9)


def test_filter_offers_the_districts_and_one_outside_entry():
    """The filter lists the districts and one "Outside the city" entry, no towns.

    1. Read the choices of the filter's place field
    2. Expect: "All locations", the 25 districts, "Outside the city"; label "Location"
    """
    field = JobFilterForm().fields["place"]
    choices = [(value, str(label)) for value, label in field.choices]

    assert choices[0] == ("", "All locations")
    assert [value for value, _ in choices[1:-1]] == DISTRICTS
    assert choices[-1] == ("outside_munich", "Outside the city")
    assert str(field.label) == "Location"


@pytest.mark.django_db
def test_outside_filter_keeps_towns_and_outside():
    """The filter entry "Outside the city" shows the jobs in towns and outside the city.

    1. Save jobs in Sendling, Ottobrunn and "outside the city"
    2. Filter by "Outside the city"
    3. Expect: the jobs in Ottobrunn and outside the city, not the one in Sendling
    """
    employer = make_employer("e@example.com")
    make_job(employer, place="sendling")
    ottobrunn = make_job(employer, place="ottobrunn")
    outside = make_job(employer, place="outside_munich")

    jobs = JobFilterForm({"place": "outside_munich"}).filter(Job.objects.all())

    assert set(jobs) == {ottobrunn, outside}


@pytest.mark.django_db
def test_a_town_as_filter_value_is_ignored():
    """?place=ottobrunn is not a filter entry, so it filters nothing (job-list.md R16).

    1. Save jobs in Sendling and Ottobrunn
    2. Filter by "ottobrunn"
    3. Expect: both jobs
    """
    employer = make_employer("e@example.com")
    sendling = make_job(employer, place="sendling")
    ottobrunn = make_job(employer, place="ottobrunn")

    jobs = JobFilterForm({"place": "ottobrunn"}).filter(Job.objects.all())

    assert set(jobs) == {sendling, ottobrunn}
