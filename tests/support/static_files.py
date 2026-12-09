"""Static files as the browser gets them, and CSS text to compare (#83, #172)."""

import re

from django.templatetags.static import static


def get_static_file(client, path):
    """Fetch a static file the way the browser does; WhiteNoise serves it."""
    response = client.get(static(path))
    if response.status_code != 200:
        return response, b""
    return response, b"".join(response.streaming_content)


def normalise_css(css):
    """CSS text without whitespace, quotes and the last ";" of a rule.

    --minify writes [data-theme=x]{a:b}, the dev build [data-theme="x"] {\\n  a: b;\\n}.
    For the browser both are the same; after this the tests see them the same too (#113).
    """
    css = re.sub(r"\s+", "", css).replace('"', "")
    return css.replace(";}", "}")
