"""Where a job stands on the map: the centre of its place (#41, docs/specs/job-places.md).

A job's point is the centre of its district, never of its address (D1): the address stays
visible only to accepted workers. "Munich area (outside the city)" has no centre (D5).

Source: the boundaries of the 25 Munich Stadtbezirke in OpenStreetMap (relations with
`boundary=administrative`, `admin_level=9` inside München), © OpenStreetMap contributors,
ODbL. Each centre is the centroid (centre of area) of its boundary, checked to lie inside
it, rounded to 3 decimal places (about 100 m); computed once on 2026-12-10 (D6). To compute
them again: fetch the boundaries with Overpass (`out geom;`) and take each polygon's
centroid.
"""

from apps.jobs.models import Place

# (latitude, longitude) per district, in the order of Place.
CENTRES = {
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
