"""Settings shared by all environments. See local.py and production.py for the rest."""

from datetime import date
from decimal import Decimal
from pathlib import Path

import environ

# config/settings/base.py -> project root is three levels up.
BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")  # silently skipped if the file does not exist


SECRET_KEY = env("SECRET_KEY")  # required, no default on purpose

DEBUG = env.bool("DEBUG", default=False)

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[])


# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "apps.accounts",
    "apps.jobs",
    "apps.translations",
    "apps.reviews",  # #38
    "apps.chat",  # #35
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # serves CSS/JS when DEBUG is off
    "django.contrib.sessions.middleware.SessionMiddleware",
    # Picks the language: cookie, then the browser's Accept-Language, then LANGUAGE_CODE
    # (#29). Where Django's docs put it: after sessions, before CommonMiddleware.
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # A logged-in user's profile language wins over the cookie (#29, i18n.md D3).
    # Needs request.user, so it comes after AuthenticationMiddleware.
    "apps.accounts.middleware.UserLanguageMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    # Needs request.user, so it comes after AuthenticationMiddleware.
    "apps.accounts.middleware.OnboardingMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.chat.context_processors.unread_messages",  # the navigation badge (#35)
                "apps.accounts.context_processors.open_appeals",  # staff's header (#45)
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Custom user with email login (apps/accounts/models.py). Must be set before the first migrate.
AUTH_USER_MODEL = "accounts.User"

# URL names (apps/accounts/urls.py, config/urls.py) for login and where to go after it.
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "home"


# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

DATABASES = {"default": env.db("DATABASE_URL")}  # required


# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

# English when the browser asks for none of our languages (#29, i18n.md D5).
LANGUAGE_CODE = "en"

# The 7 site languages, each named in its own language (D6). The same list as
# accounts.models.User.Language: settings cannot import a model, so a test keeps them equal.
LANGUAGES = [
    ("de", "Deutsch"),
    ("en", "English"),
    ("ru", "Русский"),
    ("uk", "Українська"),
    ("pl", "Polski"),
    ("ro", "Română"),
    ("tr", "Türkçe"),
]

# Our translations: locale/<code>/LC_MESSAGES/django.po and the compiled .mo, both in git
# (D4). No folder for English: the strings in the code are English (D10).
LOCALE_PATHS = [BASE_DIR / "locale"]

TIME_ZONE = "Europe/Berlin"

USE_I18N = True

USE_TZ = True


# German statutory minimum wage in euros per hour, by the date it starts (#16).
# A job is checked against the rate of its own date (jobs.models.minimum_wage_on).
# Code, not the database: a new rate needs a commit and a redeploy (decided in #15).
MINIMUM_WAGES = {
    date(2026, 1, 1): Decimal("13.90"),
    date(2027, 1, 1): Decimal("14.60"),
}


# Email
# Printed to the terminal by runserver instead of sent; production.py sends through Brevo
# (#27). Tests replace this with Django's in-memory backend.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEFAULT_FROM_EMAIL = "BauHelfer <noreply@bauhelfer.local>"


# Translating user texts (#31)
# Who translates jobs and messages, chosen like EMAIL_BACKEND: here a fake Claude that
# answers "[pl] <text>" without a key or network; production.py uses the real one.
TRANSLATION_BACKEND = "apps.translations.backends.fake_claude.FakeClaudeBackend"
# Read by translations.backends.claude; empty locally, so only the manual check uses one.
ANTHROPIC_API_KEY = env("ANTHROPIC_API_KEY", default="")
# Cost limits (#34): longer texts and texts above the daily limit are shown in the original
# (docs/specs/ai-translation.md D16, D17). 300 of the longest texts cost about $0.12.
TRANSLATION_MAX_LENGTH = 1000  # characters; also the limit of a job description
TRANSLATION_DAILY_LIMIT = 300  # new translations in the last 24 hours, whole site


# Logging (#124)
# Everything goes to stdout: Render shows it in its Logs tab (its disk is wiped on every
# deploy, so no log files). No time in the line, Render adds it. Our apps log events with
# ids only, never an email, name, phone or message text.
# Django's own default prints errors to the console only with DEBUG on and mails them
# to ADMINS (none), so a 500 on the live server left no trace. Now every logger, Django's
# too, passes its records up to the root logger's console handler, at every DEBUG value.
# The "django" entry drops Django's default handlers, so with DEBUG on an error is not
# printed twice (once to stderr, once to stdout).
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,  # keep the loggers of Django and the libraries
    "formatters": {
        "simple": {"format": "{levelname} {name} {message}", "style": "{"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",  # the default would be stderr
            "formatter": "simple",
        },
    },
    # One handler on the root logger; the others pass their records up to it. pytest's
    # caplog listens there too, so the tests see every record.
    "root": {"handlers": ["console"], "level": "WARNING"},
    "loggers": {
        # Every app's loggers are named after their module (apps.jobs.views, …), so this one
        # key covers all apps, a new one too (#172). translations: one line per call (#31).
        "apps": {"level": "INFO"},
        "config": {"level": "INFO"},  # the request log in production (#137)
        "django": {"level": "INFO"},
    },
}


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"  # collectstatic copies all static files here
STATICFILES_DIRS = [BASE_DIR / "static"]  # project-wide CSS/JS (app.css, htmx.min.js)

# Files users upload (job photos, #64). Locally they go to media/ (not in git) and the dev
# server serves them (config/urls.py); production keeps them in Supabase Storage.
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
