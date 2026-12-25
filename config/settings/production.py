"""Settings for the live server (Render). DEBUG is always off here."""

import sentry_sdk

from .base import *
from .base import env

DEBUG = False

# Error monitoring (#73, docs/specs/error-monitoring.md). Started here only, so runserver,
# the tests and CI never send anything (R3). The SDK finds Django by itself: every error in
# a request and every ERROR log line becomes an event. The DSN is required: without it the
# server does not start, instead of running unwatched (D2). It is in Sentry -> Settings ->
# Projects -> bauhelfer -> Client Keys (DSN), EU region (D1).
# The SDK's default data collection is kept on purpose for now, personal data included;
# D3 lists what it sends and the data_collection option that turns it off.
sentry_sdk.init(
    dsn=env("SENTRY_DSN"),
    environment="production",
    # The commit of this deploy, set by Render: Sentry shows after which deploy an error
    # first appeared (D6). None outside Render, not "".
    release=env("RENDER_GIT_COMMIT", default="") or None,
    traces_sample_rate=1.0,  # trace every request: where the time goes (D5)
)

# Render sets this to the service's own address, e.g. bauhelfer.onrender.com.
RENDER_EXTERNAL_HOSTNAME = env("RENDER_EXTERNAL_HOSTNAME", default="")
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS = [*ALLOWED_HOSTS, RENDER_EXTERNAL_HOSTNAME]

# One line per request in Render's logs (#137, docs/specs/request-logging.md). Right after
# WhiteNoise, so static files never reach it. A new list: base's is shared with local.py,
# where runserver prints its own request lines (D6).
_after_whitenoise = MIDDLEWARE.index("whitenoise.middleware.WhiteNoiseMiddleware") + 1
MIDDLEWARE = [
    *MIDDLEWARE[:_after_whitenoise],
    "config.middleware.RequestLogMiddleware",
    *MIDDLEWARE[_after_whitenoise:],
]

STORAGES = {
    # Uploaded photos (#64): a Supabase Storage bucket through its S3 protocol, because the
    # Render disk is wiped on every deploy (docs/specs/job-photos.md D2). Every value is
    # required: without one the server does not start, instead of writing photos to a disk
    # that loses them (D31). Values in Supabase: Storage -> Settings -> S3 Connection.
    "default": {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "endpoint_url": env("MEDIA_S3_ENDPOINT_URL"),
            "region_name": env("MEDIA_S3_REGION"),
            "access_key": env("MEDIA_S3_ACCESS_KEY_ID"),
            "secret_key": env("MEDIA_S3_SECRET_ACCESS_KEY"),
            "bucket_name": env("MEDIA_S3_BUCKET"),
            # The bucket is public (D30): photos get a fixed address the browser can cache,
            # on Supabase's public path. With custom_domain django-storages builds plain
            # URLs, never signed ones that expire. It adds "https://" itself, so one copied
            # with it (or with a "/" at the end) is trimmed: "https://https://…" would break
            # every photo without any error.
            "custom_domain": env("MEDIA_PUBLIC_URL")
            .removeprefix("https://")
            .rstrip("/"),
            # Supabase wants the bucket in the path (…/s3/job-photos/…), not in the host.
            "addressing_style": "path",
            # Names are random already; never replace a stored file by accident.
            "file_overwrite": False,
        },
    },
    # Compressed copies and a content hash in each file name (style.3f9a1c.css), so browsers
    # can cache static files for a long time. Needs collectstatic, which only runs on the
    # server.
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}

# Email (#27, docs/specs/notifications.md R15-R17): Brevo's HTTP API through django-anymail.
# Render's free plan blocks the SMTP ports, HTTPS is open (D1). Both values are required:
# without one the server does not start, instead of every email failing quietly (D12).
# The key is "bauhelfer-render" in Brevo -> SMTP & API -> API Keys; the sender is the
# project's Gmail address, confirmed in Brevo -> Senders (D2).
EMAIL_BACKEND = "anymail.backends.brevo.EmailBackend"
ANYMAIL = {"BREVO_API_KEY": env("BREVO_API_KEY")}
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL")  # "BauHelfer <…@gmail.com>"

# Translating user texts (#31, docs/specs/ai-translation.md R9): Claude instead of the fake
# translator. The key is required: without it the server does not start, instead of every
# translation failing quietly (D11). It is "bauhelfer-render" in the Claude Console.
TRANSLATION_BACKEND = "apps.translations.backends.claude.ClaudeBackend"
ANTHROPIC_API_KEY = env("ANTHROPIC_API_KEY")

# Render terminates HTTPS in front of the app and tells Django via this header.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
# HSTS: browsers remember to open the site over HTTPS only, so a typed http:// address is
# never sent in the clear. A year, since HTTPS was confirmed working in #46 (an hour before).
SECURE_HSTS_SECONDS = 365 * 24 * 60 * 60
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
