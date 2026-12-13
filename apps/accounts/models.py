"""User accounts: one User model for employers and workers, with email login."""

from datetime import timedelta
from typing import override

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.contrib.postgres.fields import ArrayField
from django.core.validators import (
    MaxLengthValidator,
    MaxValueValidator,
    MinValueValidator,
)
from django.db import models, transaction
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext, pgettext_lazy

from .validators import validate_phone

# At most one confirmation link per account in this time (#81, email-verification.md D10).
VERIFICATION_EMAIL_PAUSE = timedelta(minutes=10)


class UserManager(BaseUserManager):
    """Creates users with email as the login instead of a username."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        """Save a user with a normalized email and a hashed password."""
        if not email:
            raise ValueError("The email must be set.")
        user = self.model(email=self.normalize_email(email), **extra_fields)
        user.set_password(password)  # stores a hash, never the plain password
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        """Create a normal user (employer or worker), without admin rights."""
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        """Create an admin who can log in to /admin/ and has all permissions."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields["is_staff"] is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields["is_superuser"] is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self._create_user(email, password, **extra_fields)

    @classmethod
    @override
    def normalize_email(cls, email):
        """Lowercase the whole address, not only the domain: Anna@ and anna@ are one person."""
        return (email or "").strip().lower()

    @override
    def get_by_natural_key(self, email):
        """Find the user for authenticate(): log in with any capitalisation of the email."""
        return self.get(email__iexact=email)


class User(AbstractUser):
    """A BauHelfer account: an employer or a worker (or crew), logging in with email."""

    class Role(models.TextChoices):
        EMPLOYER = "employer", _("Employer")
        WORKER = "worker", _("Worker")

    class Language(models.TextChoices):
        GERMAN = "de", "Deutsch"
        ENGLISH = "en", "English"
        RUSSIAN = "ru", "Русский"
        UKRAINIAN = "uk", "Українська"
        POLISH = "pl", "Polski"
        ROMANIAN = "ro", "Română"
        TURKISH = "tr", "Türkçe"

    class BlockReason(models.TextChoices):
        """Why a moderator blocked the user; the user reads it at login (#45, D9, D11)."""

        FRAUD = "fraud", _("Fraud")
        ILLEGAL_WORK = "illegal_work", _("Illegal work")
        HARASSMENT = "harassment", _("Harassment")
        SPAM = "spam", _("Spam")
        FAKE_PROFILE = "fake_profile", _("Fake profile")
        OTHER = "other", _("Other")

    # Replace AbstractUser's username and first/last name with email and one name field.
    username = None
    first_name = None
    last_name = None

    email = models.EmailField(_("email"), unique=True)
    name = models.CharField(_("name"), max_length=150, blank=True)
    phone = models.CharField(
        _("phone"),
        max_length=30,
        blank=True,
        validators=[validate_phone],
        help_text=_("For example +49 151 12345678 or 0151 12345678."),
    )
    # Empty until the user picks a role in onboarding (#10); admins have none.
    role = models.CharField(_("role"), max_length=10, choices=Role.choices, blank=True)
    preferred_language = models.CharField(
        _("preferred language"),
        max_length=2,
        choices=Language.choices,
        default=Language.ENGLISH,
    )
    # One switch for the three notification emails (#27, notifications.md D3, D4); password
    # emails do not ask it. On by default: the emails are why there is a switch at all.
    email_notifications = models.BooleanField(
        _("email notifications"),
        default=True,
        help_text=_(
            "New applications and decisions on applications. Emails about your password "
            "are always sent."
        ),
    )
    # When the user showed the address is theirs (#81 fills it from a link; an admin can
    # too); empty = not confirmed. No email at all goes to an unconfirmed address: a typo or
    # someone else's address would harm the sender's reputation (#27, notifications.md D13).
    email_verified_at = models.DateTimeField(
        _("email confirmed at"), null=True, blank=True
    )
    # When the last confirmation link went out (#81, R10), for the pause between two (D10).
    verification_sent_at = models.DateTimeField(
        _("confirmation link sent at"), null=True, blank=True
    )
    # When the worker ticked "I am allowed to work in Germany" (#13); empty = not yet.
    # Their own statement, not a document check (docs/specs/work-permit.md).
    work_permit_confirmed_at = models.DateTimeField(
        _("work permit confirmed at"), null=True, blank=True
    )

    # A block by a moderator (#45, moderation.md D8, D9, D11): when, the reason the user reads
    # at login, and a note only moderators see. Kept apart from is_active, which also means
    # "address not confirmed yet" (#81).
    blocked_at = models.DateTimeField(_("blocked at"), null=True, blank=True)
    blocked_reason = models.CharField(
        _("block reason"),
        max_length=20,
        choices=BlockReason.choices,
        blank=True,
        help_text=_("Choose a reason to block the user; clear it to unblock."),
    )
    blocked_note = models.TextField(
        _("moderator's note"),
        blank=True,
        help_text=_("Only moderators see it."),
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ()  # asked by createsuperuser besides email and password

    objects = UserManager()

    def __str__(self):
        return self.email

    def can_apply(self):
        """Whether this user may apply to jobs (#22): a worker with profile and work permit."""
        return (
            self.role == self.Role.WORKER
            and hasattr(self, "worker_profile")  # False while there is no profile
            and self.work_permit_confirmed_at is not None
        )

    @property
    def is_blocked(self):
        """Whether a moderator has blocked this user (#45, moderation.md D8)."""
        return self.blocked_at is not None

    def block(self, reason):
        """Block the user: log them out for good and remove their open jobs (#45, D8, D10).

        Django's login refuses an inactive user and drops their session on the next
        request. Open and filled jobs become "removed"; done and cancelled ones stay as
        they are; their reason says the account was blocked (D21). The note is saved by
        the admin form, not here.
        """
        # Imported here, not on top: apps.jobs.models imports this module.
        from apps.jobs.models import Job

        with transaction.atomic():
            self.blocked_at = timezone.now()
            self.blocked_reason = reason
            self.is_active = False
            self.save(update_fields=["blocked_at", "blocked_reason", "is_active"])
            self.jobs.filter(status__in=[Job.Status.OPEN, Job.Status.FILLED]).update(
                status=Job.Status.REMOVED,
                removed_reason=Job.RemovalReason.ACCOUNT_BLOCKED,
                removed_at=self.blocked_at,
            )

    def block_appeal(self):
        """The appeal of the current block, or None (#45, D17, D24).

        An appeal sent before `blocked_at` belongs to an earlier block; one with a job
        is about that job, not the account.
        """
        if self.blocked_at is None:
            return None
        return self.appeals.filter(job=None, sent_at__gte=self.blocked_at).first()

    def can_appeal(self):
        """Whether the user may appeal their block now: blocked, once per block (D17)."""
        return self.is_blocked and self.block_appeal() is None

    def unblock(self):
        """Let the user log in again; the removed jobs stay removed (#45, D10, D12)."""
        self.blocked_at = None
        self.blocked_reason = ""
        self.is_active = True
        self.save(update_fields=["blocked_at", "blocked_reason", "is_active"])

    def can_get_verification_email(self):
        """Whether a confirmation link may go out now (#81, R9).

        Only to an unconfirmed address, active or not (D11), and not again within
        VERIFICATION_EMAIL_PAUSE: nobody can flood an address with our emails (D10).
        """
        if self.email_verified_at is not None or self.is_blocked:  # blocked: #45, D8
            return False
        if self.verification_sent_at is None:
            return True
        return timezone.now() - self.verification_sent_at >= VERIFICATION_EMAIL_PAUSE

    def initials(self):
        """The avatar's letters (#23): first and last word, "ML" for "Maria del Carmen López".

        A one-word name gives one letter, an empty name none (applications-list.md D13).
        """
        words = self.name.split()
        if not words:
            return ""
        if len(words) == 1:
            return words[0][0].upper()
        return (words[0][0] + words[-1][0]).upper()

    def get_profile_url(self):
        """The profile form for this user's role; the role choice while there is no role."""
        url_names = {
            self.Role.WORKER: "worker_profile_edit",
            self.Role.EMPLOYER: "employer_profile_edit",
        }
        return reverse(url_names.get(self.role, "role_select"))


class Skill(models.TextChoices):
    """Helper jobs a worker can do (#11). A fixed list, so .po files translate the names."""

    DEMOLITION = "demolition", _("Demolition")
    DEBRIS_CLEARING = "debris_clearing", _("Debris clearing")
    CARRYING = "carrying", _("Carrying materials")
    EARTHWORKS = "earthworks", _("Earthworks / digging")
    SITE_CLEANING = "site_cleaning", _("Site cleaning")
    SCAFFOLDING = "scaffolding", _("Scaffolding helper")
    MASONRY = "masonry", _("Bricklayer's helper")
    DRYWALL = "drywall", _("Drywall helper")
    PLASTERING = "plastering", _("Plastering helper")
    PAINTING = "painting", _("Painting helper")


class SpokenLanguage(models.TextChoices):
    """Languages a worker speaks; not the site language (User.preferred_language)."""

    GERMAN = "de", _("German")
    ENGLISH = "en", _("English")
    RUSSIAN = "ru", _("Russian")
    UKRAINIAN = "uk", _("Ukrainian")
    POLISH = "pl", _("Polish")
    ROMANIAN = "ro", _("Romanian")
    TURKISH = "tr", _("Turkish")
    BULGARIAN = "bg", _("Bulgarian")
    CROATIAN = "hr", _("Croatian")
    SERBIAN = "sr", _("Serbian")
    BOSNIAN = "bs", _("Bosnian")
    HUNGARIAN = "hu", _("Hungarian")
    ALBANIAN = "sq", _("Albanian")
    ARABIC = "ar", _("Arabic")
    ITALIAN = "it", _("Italian")


class WorkerProfile(models.Model):
    """What a worker or a small crew offers (#11). One per worker, filled in to apply."""

    class LegalStatus(models.TextChoices):
        GEWERBE = "gewerbe", _("Self-employed (Gewerbe)")
        MINIJOB = "minijob", _("Minijob")
        EMPLOYED = "employed", _("Employed")

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,  # deleting the account deletes the profile
        related_name="worker_profile",
        verbose_name=_("user"),
    )
    # The validators check forms; the constraint in Meta checks the database itself.
    team_size = models.PositiveSmallIntegerField(
        _("team size"),
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text=_("1 = only you. 2-10 = your crew, including you."),
    )
    # A PostgreSQL array of codes, e.g. {demolition,carrying}: no extra table needed.
    skills = ArrayField(
        models.CharField(max_length=20, choices=Skill.choices),
        verbose_name=_("skills"),
    )
    languages = ArrayField(
        models.CharField(max_length=2, choices=SpokenLanguage.choices),
        verbose_name=_("spoken languages"),
    )
    legal_status = models.CharField(
        _("legal status"), max_length=10, choices=LegalStatus.choices
    )

    class Meta:
        verbose_name = _("worker profile")
        verbose_name_plural = _("worker profiles")
        constraints = (
            models.CheckConstraint(
                condition=models.Q(team_size__gte=1, team_size__lte=10),
                name="worker_team_size_1_to_10",
            ),
        )

    def __str__(self):
        return str(self.user)

    def team_label(self):
        """Team size in words: "Individual" or "Crew of 3"."""
        if self.team_size == 1:
            return _("Individual")
        # ngettext: some languages (Russian, Polish, ...) need other forms for 2-4 and 5+.
        return ngettext("Crew of %(count)d", "Crew of %(count)d", self.team_size) % {
            "count": self.team_size
        }

    def skill_names(self):
        """The chosen skills as names in the user's language, in the chosen order."""
        return [str(Skill(code).label) for code in self.skills]

    def language_names(self):
        """The spoken languages as names in the user's language, in the chosen order."""
        return [str(SpokenLanguage(code).label) for code in self.languages]


class Trade(models.TextChoices):
    """What an employer does (#12). A fixed list, so .po files translate the names."""

    WINDOW_FITTING = "window_fitting", _("Window fitting")
    DRYWALL = "drywall", _("Drywall")
    PLASTERING = "plastering", _("Plastering")
    PAINTING = "painting", _("Painting")
    TILING = "tiling", _("Tiling")
    ROOFING = "roofing", _("Roofing")
    BRICKLAYING = "bricklaying", _("Bricklaying")
    CARPENTRY = "carpentry", _("Carpentry")
    ELECTRICAL = "electrical", _("Electrical")
    PLUMBING_HEATING = "plumbing_heating", _("Plumbing & heating")
    LANDSCAPING = "landscaping", _("Landscaping")
    DEMOLITION = "demolition", _("Demolition")
    GENERAL_CONTRACTOR = "general_contractor", _("General contractor")
    PRIVATE_PERSON = "private_person", _("Private person")
    OTHER = "other", _("Other")


class EmployerProfile(models.Model):
    """Who posts the jobs: a company or a private person (#12). One per employer."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,  # deleting the account deletes the profile
        related_name="employer_profile",
        verbose_name=_("user"),
    )
    # Optional: a private person renovating a flat has no company (spec D2).
    company_name = models.CharField(
        _("company name"),
        max_length=150,
        blank=True,
        help_text=_("Leave empty if you hire as a private person."),
    )
    # Several trades, e.g. {drywall,painting}, stored like WorkerProfile.skills (spec D1).
    trades = ArrayField(
        models.CharField(max_length=20, choices=Trade.choices),
        verbose_name=_("trades"),
    )

    class Meta:
        verbose_name = _("employer profile")
        verbose_name_plural = _("employer profiles")

    def __str__(self):
        return str(self.user)

    def display_name(self):
        """The company name, or the person's name when there is no company."""
        return self.company_name or self.user.name

    def trade_names(self):
        """The trades as names in the user's language, in the chosen order."""
        return [str(Trade(code).label) for code in self.trades]


class SiteSettings(models.Model):
    """Switches a superuser changes on the live site, without a redeploy (#81). One row.

    docs/specs/email-verification.md R13, D12: read with SiteSettings.load().
    """

    email_verification_required = models.BooleanField(
        _("email verification required"),
        default=True,
        help_text=_(
            "Off: a new account is active and logged in at once, with no confirmation "
            "email, e.g. for a demo. Its address stays unconfirmed, so it gets no emails."
        ),
    )

    class Meta:
        verbose_name = _("site settings")
        verbose_name_plural = _("site settings")

    def __str__(self):
        return str(self._meta.verbose_name)

    @override
    def save(self, *args, **kwargs):
        """Always row 1: saving a new object overwrites it, there is never a second row."""
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        """The one row; created with the defaults the first time it is asked for."""
        return cls.objects.get_or_create(pk=1)[0]


class Appeal(models.Model):
    """A user's appeal of their block, or an employer's of a removed job (#45, D16-D24).

    One model for both (D24): `job` is empty for a block. The user writes the text; a
    moderator decides in the admin and writes the answer the user reads on the site (D19).
    """

    class Decision(models.TextChoices):
        # A context of their own: "appeal" is neuter in RU / UK, an application feminine,
        # so the two cannot share one translation (moderation.md D31).
        ACCEPTED = "accepted", pgettext_lazy("appeal", "Accepted")
        REJECTED = "rejected", pgettext_lazy("appeal", "Rejected")

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,  # deleting the account deletes its appeals
        related_name="appeals",
        verbose_name=_("user"),
    )
    job = models.ForeignKey(
        "jobs.Job",  # a string: apps.jobs.models imports this module
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="appeals",
        verbose_name=_("job"),
    )
    # D18. max_length alone limits only the form's field; the validator checks the model too.
    text = models.TextField(
        _("why is this a mistake?"),
        max_length=2000,
        validators=[MaxLengthValidator(2000)],
    )
    sent_at = models.DateTimeField(_("sent at"), auto_now_add=True)
    decision = models.CharField(
        _("decision"), max_length=10, choices=Decision.choices, blank=True
    )
    answer = models.TextField(
        _("answer"), blank=True, help_text=_("The user reads it on the site.")
    )
    decided_at = models.DateTimeField(_("decided at"), null=True, blank=True)
    decided_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,  # a moderator's account may go; the decision stays
        null=True,
        blank=True,
        related_name="+",  # no user.decided_appeals: nothing needs it
        verbose_name=_("decided by"),
    )

    class Meta:
        verbose_name = _("appeal")
        verbose_name_plural = _("appeals")

    def __str__(self):
        return f"{self.user} – {self.job or _('block')}"

    def decide(self, decision, answer, moderator):
        """Record the decision; "accepted" unblocks or brings the job back (D19, D22)."""
        with transaction.atomic():
            self.decision = decision
            self.answer = answer
            self.decided_by = moderator
            self.decided_at = timezone.now()
            self.save(update_fields=["decision", "answer", "decided_by", "decided_at"])
            if decision != self.Decision.ACCEPTED:
                return
            if self.job is None:
                self.user.unblock()
            else:
                self.job.restore()
