"""Where a job stands on the map: the centre of its place (#41, docs/specs/job-places.md).

A job's point is the centre of its district or town, never of its address (D1): the address
stays visible only to accepted workers. "Munich area (outside the city)" has no centre (D5).

Source: the boundaries in OpenStreetMap, © OpenStreetMap contributors, ODbL: the 25 Munich
Stadtbezirke (`boundary=administrative`, `admin_level=9` inside München) and the 44 towns
(`admin_level=8`, chosen by D10 with the populations of Wikidata on 31 Dec 2025). Each
centre is the centroid (centre of area) of its boundary, checked to lie inside it, rounded
to 3 decimal places (about 100 m); computed once on 2026-12-10 (D6). To compute them again:
fetch the boundaries with Overpass (`out geom;`) and take each polygon's centroid.

The postcodes (iteration 3, R12): the postcode boundaries in OpenStreetMap
(`boundary=postal_code`); a postcode belongs to a place when at least 10 % of its area lies
in it, so one postcode can lead to two places. Computed once on 2026-12-11.

"Near me" (#42, docs/specs/job-map.md): the distance from the worker's point to these
centres, straight along the earth's surface (D5).
"""

from math import asin, cos, radians, sin, sqrt
from typing import NamedTuple

from apps.jobs.models import Place

# The mean radius of the earth, as the haversine formula uses it (#42, R1).
EARTH_RADIUS_KM = 6371

# (latitude, longitude) per district, in the order of Place.
DISTRICT_CENTRES = {
    Place.ALTSTADT_LEHEL: (48.141, 11.583),
    Place.LUDWIGSVORSTADT_ISARVORSTADT: (48.130, 11.562),
    Place.MAXVORSTADT: (48.149, 11.565),
    Place.SCHWABING_WEST: (48.166, 11.569),
    Place.AU_HAIDHAUSEN: (48.130, 11.595),
    Place.SENDLING: (48.115, 11.547),
    Place.SENDLING_WESTPARK: (48.117, 11.520),
    Place.SCHWANTHALERHOEHE: (48.136, 11.539),
    Place.NEUHAUSEN_NYMPHENBURG: (48.156, 11.519),
    Place.MOOSACH: (48.182, 11.511),
    Place.MILBERTSHOFEN_AM_HART: (48.196, 11.568),
    Place.SCHWABING_FREIMANN: (48.193, 11.611),
    Place.BOGENHAUSEN: (48.158, 11.643),
    Place.BERG_AM_LAIM: (48.127, 11.632),
    Place.TRUDERING_RIEM: (48.124, 11.684),
    Place.RAMERSDORF_PERLACH: (48.100, 11.639),
    Place.OBERGIESING_FASANGARTEN: (48.103, 11.593),
    Place.UNTERGIESING_HARLACHING: (48.098, 11.564),
    Place.THALKIRCHEN_OBERSENDLING_FORSTENRIED_FUERSTENRIED_SOLLN: (48.087, 11.514),
    Place.HADERN: (48.114, 11.483),
    Place.PASING_OBERMENZING: (48.153, 11.463),
    Place.AUBING_LOCHHAUSEN_LANGWIED: (48.165, 11.409),
    Place.ALLACH_UNTERMENZING: (48.193, 11.463),
    Place.FELDMOCHING_HASENBERGL: (48.215, 11.522),
    Place.LAIM: (48.136, 11.505),
}

# (latitude, longitude) per town around Munich (#41, R7), in the order of Place.
TOWN_CENTRES = {
    Place.ASCHHEIM: (48.185, 11.715),
    Place.AYING: (47.957, 11.774),
    Place.BAIERBRUNN: (48.015, 11.480),
    Place.BRUNNTHAL: (47.990, 11.692),
    Place.DACHAU: (48.268, 11.440),
    Place.EBERSBERG: (48.082, 11.981),
    Place.ERDING: (48.306, 11.914),
    Place.FELDKIRCHEN: (48.146, 11.731),
    Place.FREISING: (48.392, 11.727),
    Place.FUERSTENFELDBRUCK: (48.178, 11.229),
    Place.GARCHING_BEI_MUENCHEN: (48.248, 11.640),
    Place.GAUTING: (48.060, 11.354),
    Place.GERMERING: (48.129, 11.360),
    Place.GRAEFELFING: (48.123, 11.437),
    Place.GRASBRUNN: (48.073, 11.760),
    Place.GRUENWALD: (48.045, 11.535),
    Place.HAAR: (48.118, 11.733),
    Place.HOHENBRUNN: (48.050, 11.711),
    Place.HOEHENKIRCHEN_SIEGERTSBRUNN: (48.020, 11.739),
    Place.ISMANING: (48.241, 11.705),
    Place.KARLSFELD: (48.230, 11.463),
    Place.KIRCHHEIM_BEI_MUENCHEN: (48.182, 11.751),
    Place.LANDSBERG_AM_LECH: (48.035, 10.861),
    Place.MOOSBURG: (48.462, 11.939),
    Place.NEUBIBERG: (48.078, 11.644),
    Place.NEUFAHRN_BEI_FREISING: (48.335, 11.655),
    Place.NEURIED: (48.081, 11.439),
    Place.OBERHACHING: (48.003, 11.580),
    Place.OBERSCHLEISSHEIM: (48.248, 11.561),
    Place.OLCHING: (48.209, 11.347),
    Place.OTTOBRUNN: (48.064, 11.664),
    Place.PLANEGG: (48.103, 11.430),
    Place.PUCHHEIM: (48.161, 11.346),
    Place.PULLACH_IM_ISARTAL: (48.057, 11.519),
    Place.PUTZBRUNN: (48.083, 11.707),
    Place.SAUERLACH: (47.959, 11.636),
    Place.SCHAEFTLARN: (47.990, 11.445),
    Place.STARNBERG: (48.010, 11.333),
    Place.STRASSLACH_DINGHARTING: (47.982, 11.517),
    Place.TAUFKIRCHEN: (48.033, 11.633),
    Place.UNTERFOEHRING: (48.191, 11.662),
    Place.UNTERHACHING: (48.067, 11.620),
    Place.UNTERSCHLEISSHEIM: (48.276, 11.560),
    Place.VATERSTETTEN: (48.127, 11.793),
}

CENTRES = DISTRICT_CENTRES | TOWN_CENTRES
# The job list filter folds the towns into "outside the city" (R9, D12).
TOWNS = frozenset(TOWN_CENTRES)


def distance_km(a, b):
    """The distance in km between two points (latitude, longitude) (#42, R1).

    The haversine formula: the shortest way along a sphere, not by road (D5). The earth is
    not quite a sphere, so it can be off by up to 0.5 %: 100 m in 20 km.
    """
    latitude_a, longitude_a, latitude_b, longitude_b = map(radians, (*a, *b))
    h = (
        sin((latitude_b - latitude_a) / 2) ** 2
        + cos(latitude_a) * cos(latitude_b) * sin((longitude_b - longitude_a) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * asin(sqrt(h))


def places_within(point, km):
    """Every place whose centre is at most `km` from `point`, with its distance (#42, R2).

    69 centres in a loop: no database query. "Outside the city" has no centre, so it is
    never in the result (D6).
    """
    distances = {place: distance_km(point, centre) for place, centre in CENTRES.items()}
    return {place: distance for place, distance in distances.items() if distance <= km}


# The postcodes of each district and town (R12), in the order of Place.
POSTCODES = {
    Place.ALTSTADT_LEHEL: (
        "80331",
        "80333",
        "80538",
        "80539",
    ),
    Place.LUDWIGSVORSTADT_ISARVORSTADT: (
        "80335",
        "80336",
        "80337",
        "80469",
    ),
    Place.MAXVORSTADT: (
        "80333",
        "80335",
        "80539",
        "80636",
        "80797",
        "80798",
        "80799",
    ),
    Place.SCHWABING_WEST: (
        "80796",
        "80797",
        "80798",
        "80801",
        "80803",
        "80804",
    ),
    Place.AU_HAIDHAUSEN: (
        "81541",
        "81667",
        "81669",
        "81675",
    ),
    Place.SENDLING: (
        "81369",
        "81371",
        "81373",
    ),
    Place.SENDLING_WESTPARK: (
        "80686",
        "81369",
        "81373",
        "81377",
        "81379",
    ),
    Place.SCHWANTHALERHOEHE: ("80339",),
    Place.NEUHAUSEN_NYMPHENBURG: (
        "80634",
        "80636",
        "80637",
        "80638",
        "80639",
        "80797",
    ),
    Place.MOOSACH: (
        "80637",
        "80992",
        "80993",
        "80997",
    ),
    Place.MILBERTSHOFEN_AM_HART: (
        "80807",
        "80809",
        "80937",
    ),
    Place.SCHWABING_FREIMANN: (
        "80538",
        "80801",
        "80802",
        "80803",
        "80804",
        "80805",
        "80807",
        "80939",
    ),
    Place.BOGENHAUSEN: (
        "81675",
        "81677",
        "81679",
        "81925",
        "81927",
        "81929",
    ),
    Place.BERG_AM_LAIM: (
        "81671",
        "81673",
        "81677",
        "81825",
    ),
    Place.TRUDERING_RIEM: (
        "81825",
        "81827",
        "81829",
        "81929",
    ),
    Place.RAMERSDORF_PERLACH: (
        "81539",
        "81541",
        "81549",
        "81669",
        "81671",
        "81735",
        "81737",
        "81739",
    ),
    Place.OBERGIESING_FASANGARTEN: (
        "81539",
        "81541",
        "81549",
    ),
    Place.UNTERGIESING_HARLACHING: (
        "81543",
        "81545",
        "81547",
    ),
    Place.THALKIRCHEN_OBERSENDLING_FORSTENRIED_FUERSTENRIED_SOLLN: (
        "81379",
        "81475",
        "81476",
        "81477",
        "81479",
    ),
    Place.HADERN: (
        "80689",
        "81375",
        "81377",
    ),
    Place.PASING_OBERMENZING: (
        "80687",
        "80689",
        "81241",
        "81243",
        "81245",
        "81247",
    ),
    Place.AUBING_LOCHHAUSEN_LANGWIED: (
        "81243",
        "81245",
        "81248",
        "81249",
    ),
    Place.ALLACH_UNTERMENZING: (
        "80997",
        "80999",
        "81247",
    ),
    Place.FELDMOCHING_HASENBERGL: (
        "80933",
        "80935",
        "80995",
    ),
    Place.LAIM: (
        "80686",
        "80687",
        "80689",
    ),
    Place.ASCHHEIM: ("85609",),
    Place.AYING: ("85653",),
    Place.BAIERBRUNN: ("82065",),
    Place.BRUNNTHAL: ("85649",),
    Place.DACHAU: ("85221",),
    Place.EBERSBERG: ("85560",),
    Place.ERDING: ("85435",),
    Place.FELDKIRCHEN: ("85622",),
    Place.FREISING: (
        "85354",
        "85356",
    ),
    Place.FUERSTENFELDBRUCK: ("82256",),
    Place.GARCHING_BEI_MUENCHEN: ("85748",),
    Place.GAUTING: ("82131",),
    Place.GERMERING: ("82110",),
    Place.GRAEFELFING: ("82166",),
    Place.GRASBRUNN: ("85630",),
    Place.GRUENWALD: ("82031",),
    Place.HAAR: ("85540",),
    Place.HOHENBRUNN: (
        "85521",
        "85662",
    ),
    Place.HOEHENKIRCHEN_SIEGERTSBRUNN: ("85635",),
    Place.ISMANING: ("85737",),
    Place.KARLSFELD: ("85757",),
    Place.KIRCHHEIM_BEI_MUENCHEN: ("85551",),
    Place.LANDSBERG_AM_LECH: ("86899",),
    Place.MOOSBURG: ("85368",),
    Place.NEUBIBERG: ("85579",),
    Place.NEUFAHRN_BEI_FREISING: (
        "85375",
        "85376",
    ),
    Place.NEURIED: ("82061",),
    Place.OBERHACHING: ("82041",),
    Place.OBERSCHLEISSHEIM: ("85764",),
    Place.OLCHING: ("82140",),
    Place.OTTOBRUNN: ("85521",),
    Place.PLANEGG: ("82152",),
    Place.PUCHHEIM: ("82178",),
    Place.PULLACH_IM_ISARTAL: ("82049",),
    Place.PUTZBRUNN: ("85640",),
    Place.SAUERLACH: ("82054",),
    Place.SCHAEFTLARN: (
        "82067",
        "82069",
    ),
    Place.STARNBERG: ("82319",),
    Place.STRASSLACH_DINGHARTING: ("82064",),
    Place.TAUFKIRCHEN: ("82024",),
    Place.UNTERFOEHRING: ("85774",),
    Place.UNTERHACHING: ("82008",),
    Place.UNTERSCHLEISSHEIM: ("85716",),
    Place.VATERSTETTEN: (
        "85591",
        "85598",
        "85599",
        "85622",
        "85646",
    ),
}

# Folded alike on both sides of a search (R13, D4): "Gräfelfing", "Graefelfing" and
# "grafelfing" all become "grafelfing". The spelled-out forms first, so "ae" is not read as
# "a" + "e" after "ä" became "a".
FOLDS = (
    ("ae", "a"),
    ("oe", "o"),
    ("ue", "u"),
    ("ä", "a"),
    ("ö", "o"),
    ("ü", "u"),
    ("ß", "ss"),
)


def fold(text):
    """`text` in lower case with umlauts and their spelled-out forms made the same."""
    text = text.lower()
    for written, folded in FOLDS:
        text = text.replace(written, folded)
    return text


def find_places(query):
    """The places a search for `query` suggests, districts first, then towns (R13).

    A query shorter than 2 characters gives the 25 districts. A place is found when its name
    or one of its postcodes contains the query, folded alike. "Outside the city" is never
    found: the suggestions always add it at the end themselves (R14).
    """
    query = fold(query.strip())
    if len(query) < 2:
        return list(DISTRICT_CENTRES)
    return [
        place
        for place in POSTCODES  # the order of Place: districts, then towns
        if query in fold(place.label) or any(query in code for code in POSTCODES[place])
    ]


class PlaceGroup(NamedTuple):
    """The jobs of one place on the map: one marker at its centre (#42, R12, D3)."""

    place: Place
    point: tuple[float, float]
    jobs: list


def group_by_place(jobs):
    """The jobs grouped by place, and the jobs without a point (#42, job-map.md R12, D3).

    All jobs of a place stand on its centre (D1 of #41), so the map has one marker per
    place. A group's jobs keep the order of `jobs`; the groups follow their first job.
    Jobs "outside the city" have no centre (D5 of #41): they come back in the second list,
    for the line that sends the worker to the job list.
    """
    groups = {}
    without_point = []
    for job in jobs:
        if job.place in CENTRES:
            place = Place(job.place)
            groups.setdefault(place, PlaceGroup(place, CENTRES[place], [])).jobs.append(
                job
            )
        else:
            without_point.append(job)
    return list(groups.values()), without_point
