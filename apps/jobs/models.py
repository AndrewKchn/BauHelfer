"""Jobs: what an employer posts and workers apply to (#15), their photos (#64) and the
applications of workers (#22).
"""

import uuid
from datetime import datetime, timedelta
from typing import override

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction
from django.db.models.functions import Coalesce
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import Skill, User
from apps.translations.services import forget

from .photos import make_thumbnail

# The lowest minimum wage in settings: the floor for every job, checked by the model
# validator. The form checks the rate of the job's own date (minimum_wage_on, #16).
# Only a validator, not a database constraint: when the wage rises, old jobs at the old
# rate must still be valid (docs/specs/job.md D5).
MINIMUM_WAGE = min(settings.MINIMUM_WAGES.values())


def minimum_wage_on(day):
    """The minimum wage on `day`: the rate with the latest start date on or before it."""
    # Read settings on every call, not once at import: tests and future rates change it.
    wages = settings.MINIMUM_WAGES
    # Latest start date first, so the first one on or before the day is the right one.
    for start_date in sorted(wages, reverse=True):
        if start_date <= day:
            return wages[start_date]
    # A day before the first start date gets the earliest rate.
    return wages[min(wages)]


class Place(models.TextChoices):
    """Where a job is: a Munich district, a town around Munich, or "outside the city".

    The 25 Stadtbezirke in official order (#11), then 44 towns of the Munich region in
    alphabetical order (#41, job-places.md R6, D10), then the entry for any other place.
    """

    # Place names are proper names: the same in every language, so not translated.
    ALTSTADT_LEHEL = "altstadt_lehel", "Altstadt-Lehel"
    LUDWIGSVORSTADT_ISARVORSTADT = (
        "ludwigsvorstadt_isarvorstadt",
        "Ludwigsvorstadt-Isarvorstadt",
    )
    MAXVORSTADT = "maxvorstadt", "Maxvorstadt"
    SCHWABING_WEST = "schwabing_west", "Schwabing-West"
    AU_HAIDHAUSEN = "au_haidhausen", "Au-Haidhausen"
    SENDLING = "sendling", "Sendling"
    SENDLING_WESTPARK = "sendling_westpark", "Sendling-Westpark"
    SCHWANTHALERHOEHE = "schwanthalerhoehe", "Schwanthalerhöhe"
    NEUHAUSEN_NYMPHENBURG = "neuhausen_nymphenburg", "Neuhausen-Nymphenburg"
    MOOSACH = "moosach", "Moosach"
    MILBERTSHOFEN_AM_HART = "milbertshofen_am_hart", "Milbertshofen-Am Hart"
    SCHWABING_FREIMANN = "schwabing_freimann", "Schwabing-Freimann"
    BOGENHAUSEN = "bogenhausen", "Bogenhausen"
    BERG_AM_LAIM = "berg_am_laim", "Berg am Laim"
    TRUDERING_RIEM = "trudering_riem", "Trudering-Riem"
    RAMERSDORF_PERLACH = "ramersdorf_perlach", "Ramersdorf-Perlach"
    OBERGIESING_FASANGARTEN = "obergiesing_fasangarten", "Obergiesing-Fasangarten"
    UNTERGIESING_HARLACHING = "untergiesing_harlaching", "Untergiesing-Harlaching"
    THALKIRCHEN_OBERSENDLING_FORSTENRIED_FUERSTENRIED_SOLLN = (
        "thalkirchen_obersendling_forstenried_fuerstenried_solln",
        "Thalkirchen-Obersendling-Forstenried-Fürstenried-Solln",
    )
    HADERN = "hadern", "Hadern"
    PASING_OBERMENZING = "pasing_obermenzing", "Pasing-Obermenzing"
    AUBING_LOCHHAUSEN_LANGWIED = (
        "aubing_lochhausen_langwied",
        "Aubing-Lochhausen-Langwied",
    )
    ALLACH_UNTERMENZING = "allach_untermenzing", "Allach-Untermenzing"
    FELDMOCHING_HASENBERGL = "feldmoching_hasenbergl", "Feldmoching-Hasenbergl"
    LAIM = "laim", "Laim"
    # Towns around Munich (#41): umlauts and ß spelled out in the value.
    ASCHHEIM = "aschheim", "Aschheim"
    AYING = "aying", "Aying"
    BAIERBRUNN = "baierbrunn", "Baierbrunn"
    BRUNNTHAL = "brunnthal", "Brunnthal"
    DACHAU = "dachau", "Dachau"
    EBERSBERG = "ebersberg", "Ebersberg"
    ERDING = "erding", "Erding"
    FELDKIRCHEN = "feldkirchen", "Feldkirchen"
    FREISING = "freising", "Freising"
    FUERSTENFELDBRUCK = "fuerstenfeldbruck", "Fürstenfeldbruck"
    GARCHING_BEI_MUENCHEN = "garching_bei_muenchen", "Garching bei München"
    GAUTING = "gauting", "Gauting"
    GERMERING = "germering", "Germering"
    GRAEFELFING = "graefelfing", "Gräfelfing"
    GRASBRUNN = "grasbrunn", "Grasbrunn"
    GRUENWALD = "gruenwald", "Grünwald"
    HAAR = "haar", "Haar"
    HOHENBRUNN = "hohenbrunn", "Hohenbrunn"
    HOEHENKIRCHEN_SIEGERTSBRUNN = (
        "hoehenkirchen_siegertsbrunn",
        "Höhenkirchen-Siegertsbrunn",
    )
    ISMANING = "ismaning", "Ismaning"
    KARLSFELD = "karlsfeld", "Karlsfeld"
    KIRCHHEIM_BEI_MUENCHEN = "kirchheim_bei_muenchen", "Kirchheim bei München"
    LANDSBERG_AM_LECH = "landsberg_am_lech", "Landsberg am Lech"
    MOOSBURG = "moosburg", "Moosburg"
    NEUBIBERG = "neubiberg", "Neubiberg"
    NEUFAHRN_BEI_FREISING = "neufahrn_bei_freising", "Neufahrn bei Freising"
    NEURIED = "neuried", "Neuried"
    OBERHACHING = "oberhaching", "Oberhaching"
    OBERSCHLEISSHEIM = "oberschleissheim", "Oberschleißheim"
    OLCHING = "olching", "Olching"
    OTTOBRUNN = "ottobrunn", "Ottobrunn"
    PLANEGG = "planegg", "Planegg"
    PUCHHEIM = "puchheim", "Puchheim"
    PULLACH_IM_ISARTAL = "pullach_im_isartal", "Pullach im Isartal"
    PUTZBRUNN = "putzbrunn", "Putzbrunn"
    SAUERLACH = "sauerlach", "Sauerlach"
    SCHAEFTLARN = "schaeftlarn", "Schäftlarn"
    STARNBERG = "starnberg", "Starnberg"
    STRASSLACH_DINGHARTING = "strasslach_dingharting", "Straßlach-Dingharting"
    TAUFKIRCHEN = "taufkirchen", "Taufkirchen"
    UNTERFOEHRING = "unterfoehring", "Unterföhring"
    UNTERHACHING = "unterhaching", "Unterhaching"
    UNTERSCHLEISSHEIM = "unterschleissheim", "Unterschleißheim"
    VATERSTETTEN = "vaterstetten", "Vaterstetten"
    OUTSIDE_MUNICH = "outside_munich", _("Munich area (outside the city)")


class JobQuerySet(models.QuerySet):
    """Ready-made filters for jobs, used as Job.objects.<name>()."""

    def open(self):
        """Jobs workers can still apply to; the job list (#18) shows only these."""
        return self.filter(status=Job.Status.OPEN)

    def visible_to(self, user):
        """The jobs whose page `user` may open (#45, moderation.md D2).

        Every job but a removed one; a removed job only for its employer and the workers who
        applied to it, so both keep their traces. Exists() rather than a join: a job with
        several applications comes once.
        """
        if not user.is_authenticated:
            return self.exclude(status=Job.Status.REMOVED)
        applied = Application.objects.filter(job=models.OuterRef("pk"), worker=user)
        return self.filter(
            ~models.Q(status=Job.Status.REMOVED)
            | models.Q(employer=user)
            | models.Exists(applied)
        )

    def upcoming(self):
        """Jobs that have not started yet; the job list (#18) shows only these."""
        # A job's date and start time are Munich time, so compare them with Munich's "now",
        # not with UTC.
        now = timezone.localtime()
        later_today = models.Q(date=now.date(), start_time__gt=now.time())
        return self.filter(models.Q(date__gt=now.date()) | later_today)

    def with_workers_found(self):
        """Add `accepted_workers` to each job: the workers taken, from the same query.

        One SUM over the accepted applications per job (accept-reject.md D12), so a list of
        20 jobs costs no 20 extra queries. Coalesce: a job with none gets 0, not None.
        """
        accepted = models.Q(applications__status=Application.Status.ACCEPTED)
        return self.annotate(
            accepted_workers=Coalesce(
                models.Sum("applications__workers_accepted", filter=accepted), 0
            )
        )


class Job(models.Model):
    """One job posting: what work, where, when, for how many people and for how much."""

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        FILLED = "filled", _("Filled")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")
        # Hidden from everyone but its employer and applicants; the row stays (#45, D1, D2).
        REMOVED = "removed", _("Removed by a moderator")

    class RemovalReason(models.TextChoices):
        """Why a moderator removed the job; its employer reads it (#45, D21)."""

        ILLEGAL_WORK = "illegal_work", _("Illegal work")
        FRAUD = "fraud", _("Fraud")
        SPAM = "spam", _("Spam")
        MISLEADING = "misleading", _("Misleading")
        OTHER = "other", _("Other")
        # Set by User.block() (D10), not chosen: the job is appealed through the block.
        ACCOUNT_BLOCKED = "account_blocked", _("The employer's account was blocked")

    employer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,  # deleting the account deletes its jobs (spec D4)
        related_name="jobs",
        # Forms and the admin offer only employers in the drop-down.
        limit_choices_to={"role": User.Role.EMPLOYER},
        verbose_name=_("employer"),
    )
    # The same list as the worker skills, so jobs can be matched to workers (spec D1).
    job_type = models.CharField(_("job type"), max_length=20, choices=Skill.choices)
    # At most 1000 characters (#34, ai-translation.md D16): all a worker needs, and what
    # one translation may cost. max_length on a TextField: the form checks it and the
    # column stays "text", so the migration cannot fail on an older, longer text (D22).
    description = models.TextField(_("description"), max_length=1000)
    # The language the description is written in, found by Claude when the job is saved
    # (#32, job-translation.md D2). Empty: a language not among our 7, so every reader
    # gets a translation (D3).
    original_language = models.CharField(
        _("original language"),
        max_length=2,
        choices=User.Language.choices,
        blank=True,
    )
    address = models.CharField(_("address"), max_length=200)
    place = models.CharField(_("location"), max_length=60, choices=Place.choices)
    date = models.DateField(_("date"))
    start_time = models.TimeField(_("start time"))
    # The validators check forms; the constraints in Meta check the database itself.
    # At most 10 hours: the legal maximum per working day, § 3 ArbZG (spec D8).
    hours = models.PositiveSmallIntegerField(
        _("hours"), validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    workers_needed = models.PositiveSmallIntegerField(
        _("workers needed"), validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    # Decimal, not float: money must not turn 18.10 into 18.0999999.
    hourly_rate = models.DecimalField(
        _("hourly rate (€)"),
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(MINIMUM_WAGE)],
    )
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.OPEN
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    # When the employer marked it done (#37); the 14 days for reviews count from here
    # (#38, docs/specs/reviews.md R3, D9). Empty for every job that is not done.
    done_at = models.DateTimeField(_("done at"), null=True, blank=True, editable=False)
    # Why and when a moderator removed the job (#45, moderation.md D20, D21, D24): the
    # employer reads the reason; the time counts "one appeal per removal" (D22).
    removed_reason = models.CharField(
        _("removal reason"),
        max_length=20,
        choices=RemovalReason.choices,
        blank=True,
        help_text=_(
            "Choose a reason to remove the job; clear it to bring the job back."
        ),
    )
    removed_at = models.DateTimeField(_("removed at"), null=True, blank=True)

    # At most this many photos per job; the forms check it (docs/specs/job-photos.md D6).
    MAX_PHOTOS = 5

    objects = JobQuerySet.as_manager()  # adds Job.objects.open()

    class Meta:
        verbose_name = _("job")
        verbose_name_plural = _("jobs")
        constraints = (
            models.CheckConstraint(
                condition=models.Q(hours__gte=1, hours__lte=10),
                name="job_hours_1_to_10",
            ),
            models.CheckConstraint(
                condition=models.Q(workers_needed__gte=1, workers_needed__lte=10),
                name="job_workers_needed_1_to_10",
            ),
        )

    def __str__(self):
        return f"{self.get_job_type_display()} – {self.date}"

    @property
    def ends_at(self):
        """When the job ends, date and time: past midnight gives the next morning."""
        # A time cannot be added to, a date and time can.
        start = datetime.combine(self.date, self.start_time)
        return start + timedelta(hours=self.hours)

    @property
    def map_point(self):
        """(latitude, longitude) of the centre of the job's district, or None outside the city.

        Read from the district alone, never stored (job-places.md R3, D1): the same point for
        every job of a place, so a corrected centre moves them all.
        """
        # Imported here: places.py imports Place from this module.
        from apps.jobs.places import CENTRES

        return CENTRES.get(self.place)

    @property
    def end_time(self):
        """When the job ends: start time plus hours, the time only."""
        return self.ends_at.time()

    @property
    def is_over(self):
        """Whether the day the job ends is over, Munich time (my-applications.md R1, D8).

        The one rule for the contacts (contacts.md D4) and the "Past" tabs: on the day
        itself a late worker can still call. A night shift ends the next morning, so it is
        over only the day after that.
        """
        return timezone.localdate() > self.ends_at.date()

    @property
    def tab(self):
        """Which tab of "My jobs" this job is in (my-applications.md R22, D3, D6).

        Its status, except an open job that is over: it is "past", since it did not happen.
        A filled job stays "filled": the work probably happened, and #37 marks it done.
        """
        if self.status == self.Status.OPEN and self.is_over:
            return "past"
        return self.status

    def cancel(self):
        """Cancel this open or filled job and its accepted workers (contacts.md R2, D3,
        D9; job-done.md R10, D10).

        The accepted applications become "cancelled", so they show no contacts any more;
        pending, closed and rejected ones stay. The job row is locked, as in
        Application._lock: a second click with an old copy reads "cancelled" and stops.
        Returns the applications it cancelled: the view emails their workers (R13).
        Raises JobStateError, and changes nothing, unless the job is open or filled.
        """
        with transaction.atomic():
            status = Job.objects.select_for_update().get(pk=self.pk).status
            if status not in (self.Status.OPEN, self.Status.FILLED):
                raise JobStateError
            self.status = self.Status.CANCELLED
            self.save(update_fields=["status"])
            accepted = self.applications.filter(status=Application.Status.ACCEPTED)
            # list(): read them before update() changes the rows the queryset selects.
            cancelled = list(accepted.select_related("worker"))
            accepted.update(status=Application.Status.CANCELLED)
            for application in cancelled:
                application.status = Application.Status.CANCELLED
            return cancelled

    def workers_found(self):
        """How many workers the employer has taken: the sum over accepted applications.

        People, not applications: a crew of 2 is two workers (accept-reject.md D4).
        """
        total = self.applications.filter(status=Application.Status.ACCEPTED).aggregate(
            total=models.Sum("workers_accepted")
        )["total"]
        return total or 0  # Sum gives None when nothing is accepted

    @property
    def places_left(self):
        """How many workers the job still needs (accept-reject.md R14, R15).

        Uses `accepted_workers` when the job was loaded with with_workers_found(); else
        one query.
        """
        found = getattr(self, "accepted_workers", None)
        if found is None:
            found = self.workers_found()
        return self.workers_needed - found

    @property
    def has_started(self):
        """Whether the job's date and start time have come, Munich time (#26 R15).

        From then on workers can neither apply nor withdraw (my-applications.md D17).
        """
        now = timezone.localtime()  # Munich time, as the job's date and start time
        return (self.date, self.start_time) <= (now.date(), now.time())

    @property
    def has_ended(self):
        """Whether the work is over: start plus hours has passed, Munich time (#37 D1)."""
        # ends_at has no time zone, as the job's date and start time; so take Munich's
        # "now" without one too, as has_started compares Munich dates and times.
        return timezone.localtime().replace(tzinfo=None) >= self.ends_at

    @property
    def can_mark_done(self):
        """Whether the employer can mark this job done (job-done.md R1, D1, D2).

        Open or filled, at least one worker accepted ("found 2 of 3 and worked" counts),
        and the work is over. Done unlocks the reviews of #38, so only work that happened.
        """
        if self.status not in (self.Status.OPEN, self.Status.FILLED):
            return False
        # Through places_left: it reads the annotation of with_workers_found() when the job
        # was loaded with it, so "My jobs" asks no query per card (R5).
        found = self.workers_needed - self.places_left
        return found > 0 and self.has_ended

    @property
    def has_workers_to_rate(self):
        """Whether the employer can still rate one of this job's workers (#38, reviews.md
        R11a, D15): "Rate the workers" on "My jobs".

        can_review() of each application decides, so the rules stay in one place. Reads
        applications.all(): "My jobs" prefetches them with their reviews, so a card asks
        no query (R12).
        """
        return any(a.can_review(self.employer) for a in self.applications.all())

    def mark_done(self):
        """Mark this job done (job-done.md R2); the applications keep their statuses.

        The job row is locked and read again, as in cancel(): an old copy (another tab
        cancelled the job a moment ago) does not win. Raises JobStateError, and changes
        nothing, unless can_mark_done is true for the saved row.
        """
        with transaction.atomic():
            saved = Job.objects.select_for_update().get(pk=self.pk)
            if not saved.can_mark_done:
                raise JobStateError
            self.status = self.Status.DONE
            self.done_at = timezone.now()  # the start of the reviews (#38 R3)
            self.save(update_fields=["status", "done_at"])

    @property
    def accepts_applications(self):
        """Whether workers can still apply: open and not started yet (#19 spec R7, D2).

        The same rule as JobQuerySet.open().upcoming(), for one job already loaded: the job
        page uses it for the "Past" badge and the "Apply" button.
        """
        return self.status == self.Status.OPEN and not self.has_started

    def remove(self, reason):
        """Hide the job for a reason (#45, moderation.md D1, D20); applications stay (D3)."""
        self.status = self.Status.REMOVED
        self.removed_reason = reason
        self.removed_at = timezone.now()
        self.save(update_fields=["status", "removed_reason", "removed_at"])

    def restore(self):
        """Bring a removed job back (D20, D22): filled if it has all its workers, else open.

        The status before the removal is not kept (D3); the accepted applications tell it.
        """
        full = self.workers_found() >= self.workers_needed
        self.status = self.Status.FILLED if full else self.Status.OPEN
        self.removed_reason = ""
        self.removed_at = None
        self.save(update_fields=["status", "removed_reason", "removed_at"])

    def removal_appeal(self):
        """The employer's appeal of this removal, or None (#45, D22, D24)."""
        if self.removed_at is None:
            return None
        return self.appeals.filter(sent_at__gte=self.removed_at).first()

    def can_appeal(self):
        """Whether the employer may appeal now: removed, not by a block, once (D17, D21)."""
        return (
            self.status == self.Status.REMOVED
            and self.removed_reason != self.RemovalReason.ACCOUNT_BLOCKED
            and self.removal_appeal() is None
        )


def job_photo_path(instance, filename):
    """Where a photo is stored: a random name, never the original one (job-photos.md D7).

    Django calls this when the file is saved. The original name can hold a person's name,
    and two uploads called photo.jpg must not clash. Always .jpg: prepare_photo() turns every
    photo into a JPEG.
    """
    return f"job_photos/{uuid.uuid4().hex}.jpg"


def job_thumbnail_path(instance, filename):
    """Where a photo's small copy is stored: a random name like the photo (R24, D7)."""
    return f"job_photos/thumbs/{uuid.uuid4().hex}.jpg"


class JobPhoto(models.Model):
    """One photo of a job, already resized and without EXIF (prepare_photo(), #64)."""

    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,  # the photos go with their job
        related_name="photos",  # job.photos.all()
        verbose_name=_("job"),
    )
    # The database keeps only the path (job_photos/….jpg); the file is in the storage of
    # settings.STORAGES["default"]: media/ locally, Supabase in production.
    image = models.ImageField(_("photo"), upload_to=job_photo_path)
    # 300 × 300 for the job list (iteration 3). Empty for photos saved before it existed:
    # thumbnail_url then gives the big photo (D29).
    thumbnail = models.ImageField(
        _("thumbnail"), upload_to=job_thumbnail_path, blank=True
    )
    uploaded_at = models.DateTimeField(_("uploaded at"), auto_now_add=True)

    class Meta:
        verbose_name = _("job photo")
        verbose_name_plural = _("job photos")
        # Oldest first: the first photo is the one the job list shows. The id breaks ties
        # between photos saved in the same instant.
        ordering = ("uploaded_at", "id")

    def __str__(self):
        return self.image.name

    @override
    def save(self, *args, **kwargs):
        """Make the small copy the first time the photo is saved (R26).

        Here, not in the forms: the admin, the edit page and tests all save through this.
        Saving again keeps the copy that is there.
        """
        if self.image and not self.thumbnail:
            self.thumbnail = make_thumbnail(self.image)
        super().save(*args, **kwargs)

    @property
    def thumbnail_url(self):
        """The small copy's address, or the photo's if it has none (R27)."""
        return (self.thumbnail or self.image).url


@receiver(post_delete, sender=JobPhoto)
def delete_photo_file(sender, instance, **kwargs):
    """Delete the photo's files when its row is deleted (job-photos.md R7, R28, D8).

    Django never deletes a file by itself. A signal, not a delete() method: delete() is not
    called when the photo goes with its job or account (cascade) or in a bulk delete, but
    this signal is sent for every row. on_commit: if the transaction is rolled back, the row
    comes back, so the file must still be there.
    """
    # Both files: the photo and its small copy (R28); an old photo may have no copy.
    names = [file.name for file in (instance.image, instance.thumbnail) if file]
    storage = instance.image.storage

    def delete_files():
        for name in names:
            storage.delete(name)

    transaction.on_commit(delete_files)


@receiver(post_delete, sender=Job)
def forget_description(sender, instance, **kwargs):
    """Delete the cached translations of a deleted job's description (#32, R6, D12).

    The translations contain what the employer wrote, names and phone numbers too; they
    must not outlive the job (ai-translation.md D3). A signal for the same reason as the
    photo files above: it also runs when the job goes with its employer's account. No
    on_commit: the rows are in the same database, so a rollback brings them back too.
    """
    forget(instance.description)


class JobStateError(Exception):
    """The job is no longer in a state that allows this change."""


class ApplicationStateError(Exception):
    """The application or its job is no longer in a state that allows this decision."""


class Application(models.Model):
    """A worker's application to a job: a message and how many people they bring (#22).

    docs/specs/application.md. The employer accepts or rejects it (#24,
    docs/specs/accept-reject.md).
    """

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        ACCEPTED = "accepted", _("Accepted")
        REJECTED = "rejected", _("Rejected")
        # Nobody refused it: the job was filled by others. Pending again if the job opens
        # again (accept-reject.md D15).
        CLOSED = "closed", _("Job filled")
        # Accepted, then cancelled by the employer: not the same as refused (D13).
        CANCELLED = "cancelled", _("Cancelled")
        # The worker left by themselves; final (#26, my-applications.md D4).
        WITHDRAWN = "withdrawn", _("Withdrawn")

    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,  # the applications go with their job
        related_name="applications",  # job.applications.all()
        verbose_name=_("job"),
    )
    worker = models.ForeignKey(
        User,
        on_delete=models.CASCADE,  # deleting the account deletes its applications
        related_name="applications",  # user.applications.all()
        limit_choices_to={"role": User.Role.WORKER},
        verbose_name=_("worker"),
    )
    # A CharField, not a TextField: the column becomes varchar(500), so even code that
    # skips the form cannot save more. The form shows it as a <textarea> (spec D3).
    message = models.CharField(_("message"), max_length=500, blank=True)
    # The language the message is written in, found by Claude when it is sent (#33,
    # application-translation.md R6, D3), as Job.original_language. Empty: a language not
    # among our 7; also every application sent before #33 (D10).
    original_language = models.CharField(
        _("original language"),
        max_length=2,
        choices=User.Language.choices,
        blank=True,
    )
    # The form allows at most the team size and the workers needed (D4); the database only
    # knows the fixed range, the same as Job.workers_needed.
    workers_offered = models.PositiveSmallIntegerField(
        _("workers offered"),
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    # How many of the crew the employer took: 0 until accepted, then at most the places left
    # (accept-reject.md R1, D1).
    workers_accepted = models.PositiveSmallIntegerField(
        _("workers accepted"), default=0
    )
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.PENDING
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)

    class Meta:
        verbose_name = _("application")
        verbose_name_plural = _("applications")
        constraints = (
            # One application per worker and job (spec R2, D5): the view checks first, this
            # stops two requests that arrive at the same instant.
            models.UniqueConstraint(
                fields=("job", "worker"), name="application_one_per_worker_and_job"
            ),
            models.CheckConstraint(
                condition=models.Q(workers_offered__gte=1, workers_offered__lte=10),
                name="application_workers_offered_1_to_10",
            ),
            # Never more of a crew than it offered, even when saved outside accept().
            models.CheckConstraint(
                condition=models.Q(workers_accepted__lte=models.F("workers_offered")),
                name="application_workers_accepted_not_above_offered",
            ),
        )

    def __str__(self):
        return f"{self.worker} → {self.job}"

    @property
    def shows_contacts(self):
        """Whether the worker and the employer see each other's phone and the address.

        Only an accepted application, and only until the day the job ends is over, Munich
        time (contacts.md R1, D2, D4): on the day itself a late worker can still call. The
        one rule for the job page and "My applications" (#26). Never while a moderator has
        removed the job (#45, moderation.md D3) or blocked one of the two (D10, D14).
        """
        return (
            self.status == self.Status.ACCEPTED
            and self.job.status != Job.Status.REMOVED
            and not self.worker.is_blocked
            and not self.job.employer.is_blocked
            and not self.job.is_over
        )

    @property
    def chat_writable(self):
        """Whether the worker and the employer can write in the chat (#35, chat.md R2, D1).

        The rule of the contacts: the chat is for the days they still have to agree on
        something.
        """
        return self.shows_contacts

    @property
    def chat_readable(self):
        """Whether the two can open the chat (#35, chat.md R3, D1, D3).

        While it can be written, and afterwards if it has a message: the history stays after
        the job and after a cancel. "Has a message" instead of the status: a worker can
        withdraw an accepted application, so "withdrawn" does not say it was accepted, and a
        chat that was never writable has no message. `has_messages` comes from
        chat.models.with_has_messages() when the list loaded it, otherwise one query.
        """
        if self.chat_writable:
            return True
        if hasattr(self, "has_messages"):
            return self.has_messages
        return self.messages.exists()

    @property
    def tab(self):
        """Which tab of "My applications" this application is in (my-applications.md R2).

        Its status, except: a pending or "Job filled" one of a cancelled job is
        "cancelled", since nobody will answer it (D9; "Job filled" since #37, job-done.md
        D13); an accepted one of a done job is "done" (#37 D6); a pending or "Job filled"
        one of a job that is over is "past": it is over and did not happen (D3).
        """
        # Every application of a removed job, in the tab the employer sees too: "Cancelled"
        # would not tell it from a job the employer cancelled (#45, moderation.md D7).
        if self.job.status == Job.Status.REMOVED:
            return Job.Status.REMOVED
        waiting = self.status in (self.Status.PENDING, self.Status.CLOSED)
        if waiting and self.job.status == Job.Status.CANCELLED:
            return self.Status.CANCELLED
        # The next step of an accepted application: #38 asks for a review there.
        if self.status == self.Status.ACCEPTED and self.job.status == Job.Status.DONE:
            return "done"
        if waiting and self.job.is_over:
            return "past"
        return self.status

    def _lock(self, job_statuses=(Job.Status.OPEN,), statuses=(Status.PENDING,)):
        """Lock the job row, then read this application and its job again.

        Called inside transaction.atomic(). A second decision on the same job (a double
        tap, another tab) waits here until the first one has finished, and then reads what
        the first one saved, not the old copy it was loaded with (accept-reject.md D6).
        Raises ApplicationStateError unless the job and the application are in the given
        statuses.
        """
        self.job = Job.objects.select_for_update().get(pk=self.job_id)
        self.refresh_from_db(fields=["status", "workers_accepted"])
        if self.job.status not in job_statuses or self.status not in statuses:
            raise ApplicationStateError

    def _reopen_job(self):
        """Open the job again if it was filled; its closed applications are pending again.

        A place was freed (accept-reject.md D14, D15): nobody refused the closed ones.
        Called inside the transaction of cancel() and withdraw(), after _lock(). Returns
        True if the job was filled and is open now.
        """
        if self.job.status != Job.Status.FILLED:
            return False
        self.job.status = Job.Status.OPEN
        self.job.save(update_fields=["status"])
        self.job.applications.filter(status=self.Status.CLOSED).update(
            status=self.Status.PENDING
        )
        return True

    def accept(self):
        """Take as many of the crew as places are left; fill the job if it is full now.

        accept-reject.md R3, D1, D15. When the job is filled, every other pending
        application of it is closed ("Job filled"). Raises ApplicationStateError, and
        changes nothing, unless the job is open and this application pending.
        """
        with transaction.atomic():
            self._lock()
            places_left = self.job.workers_needed - self.job.workers_found()
            self.workers_accepted = min(self.workers_offered, places_left)
            self.status = self.Status.ACCEPTED
            self.save(update_fields=["status", "workers_accepted"])
            if self.workers_accepted == places_left:
                self.job.status = Job.Status.FILLED
                self.job.save(update_fields=["status"])
                # One UPDATE for all of them; this one is accepted already, so not in it.
                self.job.applications.filter(status=self.Status.PENDING).update(
                    status=self.Status.CLOSED
                )

    def reject(self):
        """Reject this application (R4); the same rules and lock as accept()."""
        with transaction.atomic():
            self._lock()
            self.status = self.Status.REJECTED
            self.save(update_fields=["status"])

    def cancel(self):
        """Cancel an accepted worker; a filled job opens again (R18, D13-D15).

        The applications closed when the job filled are pending again: nobody refused
        them. Returns True if the job was filled and is open again. Raises
        ApplicationStateError, and changes nothing, unless this application is accepted
        and the job open or filled.
        """
        with transaction.atomic():
            self._lock(
                job_statuses=(Job.Status.OPEN, Job.Status.FILLED),
                statuses=(self.Status.ACCEPTED,),
            )
            self.status = self.Status.CANCELLED
            self.save(update_fields=["status"])
            return self._reopen_job()

    # What a worker can withdraw, and from which jobs (my-applications.md R16, D5).
    WITHDRAWABLE = (Status.PENDING, Status.CLOSED, Status.ACCEPTED)
    WITHDRAWABLE_FROM = (Job.Status.OPEN, Job.Status.FILLED)

    @property
    def can_withdraw(self):
        """Whether the worker can still withdraw it: in play, and the job not started.

        my-applications.md R16, D5, D17. The card shows "Withdraw" only then; withdraw()
        checks the same again after locking.
        """
        return (
            self.status in self.WITHDRAWABLE
            and self.job.status in self.WITHDRAWABLE_FROM
            and not self.job.has_started
        )

    def withdraw(self):
        """The worker leaves: "withdrawn"; a place they took is free again (R17, D18).

        Like cancel(): a filled job opens again. Returns True if it did. Raises
        ApplicationStateError, and changes nothing, unless can_withdraw, read again under
        the lock: the employer may have decided in the meantime.
        """
        with transaction.atomic():
            self._lock(job_statuses=self.WITHDRAWABLE_FROM, statuses=self.WITHDRAWABLE)
            if self.job.has_started:
                raise ApplicationStateError
            took_a_place = self.status == self.Status.ACCEPTED
            self.status = self.Status.WITHDRAWN
            self.save(update_fields=["status"])
            return took_a_place and self._reopen_job()

    # How long after "done" both sides can rate each other (#38, reviews.md D3).
    REVIEW_PERIOD = timedelta(days=14)

    @property
    def review_deadline(self):
        """When the reviews of this work close: 14 days after "done"; None before (R4)."""
        if self.job.done_at is None:
            return None
        return self.job.done_at + self.REVIEW_PERIOD

    @property
    def reviews_open(self):
        """Whether the 14 days for reviews are running now (R4, D3).

        False before "done" and for a job marked done before #38, which has no done_at
        (D9).
        """
        deadline = self.review_deadline
        return deadline is not None and timezone.now() < deadline

    def review_by(self, user):
        """`user`'s review of this application, or None.

        Reads reviews.all(): with prefetch_related("reviews") the pages ask no query per
        card (R12); without it, one query for the two reviews an application can have.
        """
        return next((r for r in self.reviews.all() if r.author_id == user.pk), None)

    def can_review(self, user):
        """Whether `user` can rate the other side of this work now (#38, reviews.md R5).

        Only work that happened: an accepted application of a done job (D1), within the 14
        days (D3), by its worker or its job's employer, once each (D6). A method, not a
        property, as the answer depends on who asks.
        """
        if self.status != self.Status.ACCEPTED or self.job.status != Job.Status.DONE:
            return False
        if not self.reviews_open:
            return False
        if user.pk not in (self.worker_id, self.job.employer_id):
            return False
        return self.review_by(user) is None


@receiver(post_delete, sender=Application)
def forget_message(sender, instance, **kwargs):
    """Delete the cached translations of a deleted application's message (#33, R13, D7).

    As forget_description() above: the message may hold a name or a phone number and must
    not outlive its application. A signal, so it also runs when the application goes with
    its job or with the worker's account (CASCADE). Messages are never edited, so this is
    the only place that forgets them.
    """
    forget(instance.message)
