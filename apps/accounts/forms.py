"""Forms for signing up, logging in, choosing a role, the profiles and the user admin."""

import logging
from typing import override

from django import forms
from django.contrib.auth.forms import (
    AdminUserCreationForm,
    AuthenticationForm,
    PasswordResetForm,
    UserChangeForm,
    UserCreationForm,
)
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .models import (
    Appeal,
    EmployerProfile,
    Skill,
    SpokenLanguage,
    Trade,
    User,
    WorkerProfile,
)
from .ratelimit import LOGIN_BY_EMAIL, LOGIN_BY_IP, client_ip, email_key

# "apps.accounts.forms". Ids only, never an email or an IP (#124, rate-limits.md R7).
logger = logging.getLogger(__name__)


# Django's admin forms are tied to the default User with a username field;
# these point them at our model and its email login.
class UserAdminCreationForm(AdminUserCreationForm):
    """The admin "Add user" form: email and password instead of username."""

    class Meta(AdminUserCreationForm.Meta):
        model = User
        fields = ("email",)


class UserAdminChangeForm(UserChangeForm):
    """The admin form for editing an existing user."""

    class Meta(UserChangeForm.Meta):
        model = User


class SignupForm(UserCreationForm):
    """The public registration form: email and the password twice.

    UserCreationForm checks that both passwords match, runs the password validators from
    settings and saves the password as a hash. Role, name and phone come later (#10-#12).
    """

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("email",)


class ConfirmedPasswordResetForm(PasswordResetForm):
    """Django's reset form, sending only to confirmed addresses (#27, notifications.md R21).

    For any other address it does what it does for an unknown one: the same "Check your
    email" page and no email, so the form never tells which addresses have an account.
    """

    @override
    def get_users(self, email):
        """The accounts Django would email, minus those with an unconfirmed address."""
        return (user for user in super().get_users(email) if user.email_verified_at)


class LoginForm(AuthenticationForm):
    """Django's login form with an error text that fits email login, and a hint (#81).

    The default text says "both fields may be case-sensitive", but our email is not:
    UserManager.get_by_natural_key finds the user in any capitalisation.
    """

    def __init__(self, *args, **kwargs):
        """Replace the "wrong email or password" text, add the hint, keep Django's others."""
        super().__init__(*args, **kwargs)
        self.error_messages = {
            **self.error_messages,
            "invalid_login": _("Wrong email or password."),
            "unconfirmed": _(
                "Please confirm your email first. We sent you a link when you signed up."
            ),
            "blocked": _(
                "Your account was blocked by a moderator. Reason: %(reason)s."
            ),
            # The same for every address and for the IP limit (#91, rate-limits.md R5).
            "rate_limited": _(
                "Too many failed login attempts. Please try again in 15 minutes or "
                "reset your password."
            ),
        }
        # Who typed the right password of a blocked account; LoginView sends them to
        # /blocked/ (#45, moderation.md D16). None for everyone else.
        self.blocked_user = None

    @override
    def clean(self):
        """Django's password check, but not while the email or the IP is blocked (#91).

        docs/specs/rate-limits.md R5, R6: a blocked try is refused before the password is
        checked (D5) and is not counted (D10). A failed check counts one for the email and
        one for the IP; a successful one resets the email's count only (D6).
        """
        email = email_key(self.cleaned_data.get("username"))
        ip = client_ip(self.request) if self.request else ""
        if LOGIN_BY_EMAIL.is_exceeded(email) or LOGIN_BY_IP.is_exceeded(ip):
            raise forms.ValidationError(
                self.error_messages["rate_limited"], code="rate_limited"
            )
        try:
            cleaned_data = super().clean()
        except forms.ValidationError:
            self.count_failure(email, ip)
            raise
        LOGIN_BY_EMAIL.reset(email)
        return cleaned_data

    def count_failure(self, email, ip):
        """Count a failed login; log the moment a block starts, once (R7, D7)."""
        if LOGIN_BY_EMAIL.hit(email):
            user = User.objects.filter(email__iexact=email).first()
            if user is None:
                logger.warning("Login blocked: unknown account")
            else:
                logger.warning("Login blocked: user_id=%s", user.pk)
        if LOGIN_BY_IP.hit(ip):
            logger.warning("Login blocked by IP")

    @override
    def get_invalid_login_error(self):
        """The hint for an unconfirmed account with the right password, else the usual error.

        Django's ModelBackend refuses inactive users, so authenticate() failed for them too
        (docs/specs/email-verification.md R6, D2). The hint needs the right password, so it
        does not show which addresses are registered. The same way, an account blocked by a
        moderator reads the block and its reason, before the hint (#45, moderation.md D13).
        """
        try:
            user = User.objects.get_by_natural_key(self.cleaned_data.get("username"))
        except User.DoesNotExist:
            return super().get_invalid_login_error()
        if not user.check_password(self.cleaned_data.get("password")):
            return super().get_invalid_login_error()
        if user.is_blocked:
            self.blocked_user = user
            return forms.ValidationError(
                self.error_messages["blocked"],
                code="blocked",
                params={"reason": user.get_blocked_reason_display()},
            )
        if not user.is_active and user.email_verified_at is None:
            return forms.ValidationError(
                self.error_messages["unconfirmed"], code="unconfirmed"
            )
        return super().get_invalid_login_error()


class AppealForm(forms.ModelForm):
    """An appeal of a block or of a job's removal: one field (#45, moderation.md D18).

    The label and the 2000 characters come from Appeal.text; the view sets the user and
    the job.
    """

    class Meta:
        model = Appeal
        fields = ("text",)
        # A box for a few lines; maxlength="2000" comes from the model field by itself.
        widgets = {  # noqa: RUF012
            "text": forms.Textarea(attrs={"rows": 4, "class": "textarea w-full"})
        }


class ResendVerificationForm(forms.Form):
    """ "Send the link again": only the email (#81, docs/specs/email-verification.md R8)."""

    email = forms.EmailField(label=_("Email"), max_length=254)


class AccountDeleteForm(forms.Form):
    """ "Delete account": the user's own password (#44, account-deletion.md D4).

    Only the password stops someone else holding an unlocked phone; a typed email or a
    button alone would not. `user` is the logged-in user whose password is checked.
    """

    password = forms.CharField(
        label=_("Your password"),
        strip=False,  # a password may start or end with a space
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_password(self):
        password = self.cleaned_data["password"]
        if not self.user.check_password(password):
            raise forms.ValidationError(_("Wrong password."), code="wrong_password")
        return password


class RoleForm(forms.ModelForm):
    """Onboarding: the user picks "employer" or "worker" (#10).

    Only the role field is listed, so other fields sent with the form (like is_staff)
    are ignored. Django checks the value against User.Role, so "admin" is rejected.
    """

    class Meta:
        model = User
        fields = ("role",)

    def __init__(self, *args, **kwargs):
        """Make the role required: the model allows an empty role only for admins."""
        super().__init__(*args, **kwargs)
        self.fields["role"].required = True


class NameAndPhoneForm(forms.ModelForm):
    """The user's own name, phone and email switch, shown on the profile forms (#11).

    These live on User, not on the profile, so the profile page uses two forms at once.
    Both roles use this form, so both get the "Email notifications" checkbox (#27, D4).
    """

    class Meta:
        model = User
        fields = ("name", "phone", "email_notifications")
        widgets = {  # noqa: RUF012
            "email_notifications": forms.CheckboxInput(attrs={"class": "checkbox"}),
        }

    def __init__(self, *args, **kwargs):
        """Make the name required: employers need to know who applied (spec D5)."""
        super().__init__(*args, **kwargs)
        self.fields["name"].required = True
        # type="tel" opens the number keyboard on phones; the check itself is on the model.
        phone = self.fields["phone"]
        phone.widget.input_type = "tel"
        # Who sees the phone, after the model's format example (#25, contacts.md R7, D10):
        # here, not on the model, so no migration. Built per form, in the user's language.
        phone.help_text = f"{phone.help_text} " + _(
            "Optional. Shown only to the people you work with, until the day of the job "
            "is over."
        )


class WorkerUserForm(NameAndPhoneForm):
    """Name and phone plus the work-permit checkbox, for workers only (#13, spec D4).

    The box is required, so a worker profile cannot be saved without it. The model stores a
    date, not a yes/no: save() fills it in the first time (spec D2, D5).
    """

    work_permit = forms.BooleanField(
        label=_("I am allowed to work in Germany"),
        help_text=_(
            "For example as an EU citizen, or with a residence permit that allows work."
        ),
        widget=forms.CheckboxInput(attrs={"class": "checkbox"}),
    )

    def __init__(self, *args, **kwargs):
        """Tick the box for a worker who has already confirmed."""
        super().__init__(*args, **kwargs)
        self.fields["work_permit"].initial = (
            self.instance.work_permit_confirmed_at is not None
        )

    @override
    def save(self, commit=True):
        """Save name and phone; store the date of the first confirmation only."""
        user = super().save(commit=False)
        if user.work_permit_confirmed_at is None:
            user.work_permit_confirmed_at = timezone.now()
        if commit:
            user.save()
        return user


class WorkerProfileForm(forms.ModelForm):
    """The worker profile: team size, skills, languages and legal status (#11).

    No user field: the view always saves the profile for the logged-in user.
    """

    # An ArrayField gets a comma-separated text box by default; checkboxes are easier.
    skills = forms.MultipleChoiceField(
        label=_("Skills"),
        choices=Skill.choices,
        widget=forms.CheckboxSelectMultiple(attrs={"class": "checkbox"}),
    )
    languages = forms.MultipleChoiceField(
        label=_("Languages you speak"),
        choices=SpokenLanguage.choices,
        widget=forms.CheckboxSelectMultiple(attrs={"class": "checkbox"}),
    )
    # Declared here, so the radio buttons have no empty "---------" choice.
    legal_status = forms.ChoiceField(
        label=_("Legal status"),
        choices=WorkerProfile.LegalStatus.choices,
        widget=forms.RadioSelect(attrs={"class": "radio"}),
    )

    class Meta:
        model = WorkerProfile
        fields = ("team_size", "skills", "languages", "legal_status")

    def __init__(self, *args, **kwargs):
        """Let the browser's number field allow only 1-10, like the model."""
        super().__init__(*args, **kwargs)
        self.fields["team_size"].widget.attrs.update(min=1, max=10)


class EmployerProfileForm(forms.ModelForm):
    """The employer profile: company name and trades (#12).

    No user field: the view always saves the profile for the logged-in user.
    """

    # Checkboxes instead of the ArrayField's comma-separated text box, as for skills.
    trades = forms.MultipleChoiceField(
        label=_("Trades"),
        choices=Trade.choices,
        widget=forms.CheckboxSelectMultiple(attrs={"class": "checkbox"}),
    )

    class Meta:
        model = EmployerProfile
        fields = ("company_name", "trades")
