"""Where a job stands on the map: the centre of its place (#41, docs/specs/job-places.md).

A job's point is the centre of its district or town, never of its address (D1): the address
stays visible only to accepted workers. "Munich area (outside the city)" has no centre (D5).

Source: the boundaries in OpenStreetMap, © OpenStreetMap contributors, ODbL: the 25 Munich
Stadtbezirke (`boundary=administrative`, `admin_level=9` inside München) and the 44 towns
(`admin_level=8`, chosen by D10 with the populations of Wikidata on 31 Dec 2025). Each
centre is the centroid (centre of area) of its boundary, checked to lie inside it, rounded
to 3 decimal places (about 100 m); computed once on 2026-12-10 (D6). To compute them again:
fetch the boundaries with Overpass (`out geom;`) and take each polygon's centroid.
"""

from apps.jobs.models import Place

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
