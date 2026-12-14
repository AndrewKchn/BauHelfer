"""E2E tests: saves the "built" screenshots next to the mockups in docs/mockups/built/ (#95).

Not a regular test: the name has no `test_` prefix, so `uv run pytest` skips it. Run it on
purpose when a ticket changes a screen from docs/mockups/ (CLAUDE.md, ticket workflow step 3):

    uv run pytest tests/e2e/built_screenshots.py

It fills the test database with made-up jobs and accounts (never real data) and overwrites
the PNGs: 390 px wide like the mockups, light theme, full page. A ticket that adds a screen
adds one `shoot()` line here.
"""

import datetime
import io
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.utils import timezone
from PIL import Image, ImageDraw
from playwright.sync_api import expect

from apps.accounts.models import EmployerProfile, WorkerProfile
from apps.chat.models import Message
from apps.jobs.models import Application, Job, JobPhoto
from apps.reviews.models import Review
from apps.translations.models import Translation
from apps.translations.services import source_hash
from tests.support.factories import make_job

from .helpers import PASSWORD, log_in

pytestmark = [pytest.mark.django_db, pytest.mark.story(95)]

User = get_user_model()
OUT = Path("docs/mockups/built")
MOCKUP = {"width": 390, "height": 844}
LAPTOP = {"width": 1440, "height": 900}  # the job list next to its map (#191)
DAY = datetime.timedelta(days=1)


def photo_bytes(colour):
    """A made-up 'photo': a coloured picture with a few shapes."""
    image = Image.new("RGB", (1200, 900), colour)
    draw = ImageDraw.Draw(image)
    draw.rectangle((150, 350, 1050, 900), fill=(120, 110, 100))
    draw.polygon([(100, 380), (600, 120), (1100, 380)], fill=(90, 80, 70))
    buffer = io.BytesIO()
    image.save(buffer, "JPEG")
    return buffer.getvalue()


def shoot(page, path, name):
    """Open `path` and save a full-page screenshot as docs/mockups/built/<name>.png."""
    page.goto(path)
    page.wait_for_load_state("networkidle")
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=True)


def test_save_built_screenshots(page):
    """Save the built screenshots of the screens that exist.

    1. Create an employer with three open jobs (one with three photos, one with two
       applications, one of them accepted) and a cancelled one, and a worker; Ivan with
       an accepted, a pending and a past application (#26); Andrii rated three times by
       another employer, both sides (#39); a chat of the employer with the accepted Mehmet
       (#35)
    2. Open the job list and the job map with "Near me" (#42) as a guest, the job page
       as the worker, the chat with Mehmet, "Post a job", "My jobs", the job page with
       the applications and Andrii's worker page as the employer, "My applications" as
       Ivan, on a 390 x 844 screen in the light theme; the job list once more on a
       1440 x 900 laptop screen (#191)
    3. Expect: one full-page PNG per screen in docs/mockups/built/
    """
    OUT.mkdir(exist_ok=True)
    employer = User.objects.create_user(
        email="max@example.com", password=PASSWORD, role="employer", name="Max Huber"
    )
    EmployerProfile.objects.create(
        user=employer, company_name="Huber Bau GmbH", trades=["demolition"]
    )
    today = timezone.localdate()
    job = make_job(
        employer,
        job_type="carrying",
        description="Carry 200 tiles to the third floor, no lift. Gloves provided.",
        address="Lindwurmstraße 125",
        place="sendling",
        date=today + 2 * DAY,
        workers_needed=3,
        hourly_rate="18.50",
    )
    for colour in ("#d9822b", "#7a8a99", "#b5a47a"):
        JobPhoto.objects.create(
            job=job, image=ContentFile(photo_bytes(colour), name="p.jpg")
        )
    demolition = make_job(
        employer,
        job_type="demolition",
        address="Belgradstraße 9",
        place="schwabing_west",
        date=today + 3 * DAY,
    )
    make_job(
        employer,
        job_type="site_cleaning",
        address="Fürstenrieder Straße 50",
        place="laim",
        date=today + 5 * DAY,
        hours=4,
    )
    # A cancelled job, so "My jobs" shows a second group badge (#20); the job list shows
    # open jobs only.
    make_job(
        employer,
        job_type="painting",
        place="laim",
        date=today + 6 * DAY,
        status="cancelled",
    )
    worker = User.objects.create_user(
        email="ana@example.com", password=PASSWORD, role="worker", name="Ana"
    )
    WorkerProfile.objects.create(
        user=worker,
        team_size=2,  # a crew, so the apply form shows "Workers I bring" (#22)
        skills=["carrying"],
        languages=["de"],
        legal_status="gewerbe",
    )
    worker.work_permit_confirmed_at = timezone.now()
    worker.save()
    # Two applications to the demolition job, for its employer's page (#23); Ana applies
    # to nothing, so the job page above still shows her the apply form.
    # Mehmet has a phone: accepted, it is shown to the employer (#25).
    for email, name, phone, team, skills, message in (
        (
            "andrii@example.com",
            "Andrii Petrenko",
            "",
            2,
            ["demolition"],
            "We are a crew of two.",
        ),
        ("mehmet@example.com", "Mehmet Kaya", "+49 151 2345678", 1, ["carrying"], ""),
    ):
        applicant = User.objects.create_user(
            email=email,
            password=PASSWORD,
            role="worker",
            name=name,
            phone=phone,
            work_permit_confirmed_at=timezone.now(),
        )
        WorkerProfile.objects.create(
            user=applicant,
            team_size=team,
            skills=skills,
            languages=["uk"],
            legal_status="gewerbe",
        )
        # In Ukrainian (#33): the employer reads it translated, "Translated from
        # Ukrainian by AI" as on the mockup; the fake translator marks it "[en] …".
        Application.objects.create(
            job=demolition,
            worker=applicant,
            workers_offered=team,
            message=message,
            original_language="uk",
        )
    # Mehmet accepted (#24): "1 of 2 workers found", the bar, "Cancel", and Andrii's crew
    # of 2 gets "Accept 1 of 2" with the "fills the job" warning.
    Application.objects.filter(worker__email="mehmet@example.com").update(
        status=Application.Status.ACCEPTED, workers_accepted=1
    )

    # Ivan's applications for "My applications" (#26): accepted to a filled job (the
    # contact box), pending with a message, and one to a job that is over ("Past"). None
    # changes the job list or Ana's job page: the filled and the past job are not listed,
    # and a pending application takes no place.
    ivan = User.objects.create_user(
        email="ivan@example.com",
        password=PASSWORD,
        role="worker",
        name="Ivan Petrenko",
        work_permit_confirmed_at=timezone.now(),
    )
    WorkerProfile.objects.create(
        user=ivan,
        team_size=2,
        skills=["demolition"],
        languages=["uk"],
        legal_status="gewerbe",
    )
    employer.phone = "+49 170 7654321"
    employer.save()
    filled = make_job(
        employer,
        job_type="demolition",
        address="Kurfürstenstraße 12",
        place="maxvorstadt",
        date=today + 4 * DAY,
        status="filled",
    )
    Application.objects.create(
        job=filled,
        worker=ivan,
        workers_offered=2,
        workers_accepted=2,
        status=Application.Status.ACCEPTED,
    )
    Application.objects.create(
        job=job, worker=ivan, workers_offered=2, message="We are a crew of two."
    )
    over = make_job(
        employer, job_type="site_cleaning", place="laim", date=today - 2 * DAY
    )
    Application.objects.create(job=over, worker=ivan)

    # Andrii's reviews (#39): three done jobs of another employer, so Max's own pages do
    # not change; both sides rated, so the reviews are visible (ratings.md D2).
    meier = User.objects.create_user(
        email="karl@example.com", password=PASSWORD, role="employer", name="Karl Meier"
    )
    EmployerProfile.objects.create(
        user=meier, company_name="Trockenbau Meier", trades=["drywall"]
    )
    andrii = User.objects.get(email="andrii@example.com")
    for days, job_type, stars, tags in (
        (20, "site_cleaning", 5, ["on_time", "clean_site"]),
        (12, "demolition", 4, ["on_time"]),
        (5, "carrying", 5, ["on_time", "careful_work"]),
    ):
        done = make_job(
            meier,
            job_type=job_type,
            date=today - days * DAY,
            status=Job.Status.DONE,
            done_at=timezone.now() - (days - 1) * DAY,
        )
        work = Application.objects.create(
            job=done,
            worker=andrii,
            workers_offered=2,
            workers_accepted=2,
            status=Application.Status.ACCEPTED,
        )
        Review.objects.create(application=work, author=meier, rating=stars, tags=tags)
        Review.objects.create(application=work, author=andrii, rating=5)

    # The chat of Max and the accepted Mehmet (#35), the talk of the mockup over two days.
    # Shot first among Max's pages: opening it reads Mehmet's messages, so the unread
    # badge does not show on the others. Mehmet writes Turkish; Max reads the English
    # translations sending saved in the cache (#36), with their labels.
    mehmet_application = Application.objects.get(worker__email="mehmet@example.com")
    mehmet = mehmet_application.worker
    for minutes_ago, sender, text, language, english in (
        (
            26 * 60,
            mehmet,
            "Merhaba! Evin yakınında minibüs için park yeri var mı?",
            "tr",
            "Hello! Is there parking near the house for a van?",
        ),
        (25 * 60, employer, "Yes, in the yard. Drive in through the gate.", "en", None),
        (
            90,
            mehmet,
            "Teşekkürler. Kendi kırıcı matkabımı getireyim mi, yoksa sizde var mı?",
            "tr",
            "Thanks. Should I bring my own hammer drill, or do you have one?",
        ),
        (80, employer, "We have two. See you at 7.", "en", None),
    ):
        message = Message.objects.create(
            application=mehmet_application,
            sender=sender,
            text=text,
            original_language=language,
        )
        if english:
            Translation.objects.create(
                source_hash=source_hash(text), target_language="en", text=english
            )
        Message.objects.filter(pk=message.pk).update(
            created_at=timezone.now() - datetime.timedelta(minutes=minutes_ago)
        )

    # live_server does not serve uploads (in-memory storage): answer every photo address.
    picture = photo_bytes("#d9822b")
    page.route(
        "**/media/**",
        lambda route: route.fulfill(body=picture, content_type="image/jpeg"),
    )
    page.emulate_media(color_scheme="light")
    page.set_viewport_size(MOCKUP)
    shoot(page, "/jobs/", "jobs-list")  # a guest gets the landing page at / (#84)
    # "Near me" in Ludwigsvorstadt, 10 km: the three jobs and "You" (#42); tiles from OSM.
    shoot(page, "/jobs/map/?near=48.13,11.56&km=10", "map")
    # On a laptop (#191): filters | list | map from 1366 px, the header over them.
    page.set_viewport_size(LAPTOP)
    shoot(page, "/jobs/", "jobs-list-laptop")
    page.set_viewport_size(MOCKUP)
    log_in(page, "ana@example.com")
    shoot(page, f"/jobs/{job.pk}/", "job-detail")
    page.context.clear_cookies()
    log_in(page, "max@example.com")
    shoot(page, f"/chat/{mehmet_application.pk}/", "chat")
    # With suggestions open: the place search of #41 is what replaced the mockup's "Found on
    # the map" line.
    page.goto("/jobs/new/")
    page.get_by_label("Location").fill("8136")
    # Three suggestions: Sendling, Sendling-Westpark, the outside entry (not the districts
    # of the focus request).
    expect(page.locator("#place-suggestions [data-place]")).to_have_count(3)
    page.screenshot(path=str(OUT / "post-a-job.png"), full_page=True)
    shoot(page, "/jobs/mine/", "my-jobs")
    shoot(page, f"/jobs/{demolition.pk}/", "job-applications")
    shoot(page, f"/accounts/workers/{andrii.pk}/", "worker-profile")
    page.context.clear_cookies()
    log_in(page, "ivan@example.com")
    shoot(page, "/jobs/applications/", "my-applications")
