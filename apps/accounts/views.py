"""Views for account pages. Login extends Django's view; logout and password reset use it as is."""

import datetime
import logging
from typing import override

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth import views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone, translation
from django.utils.decorators import method_decorator
from django.utils.http import urlsafe_base64_decode
from django.utils.translation import gettext_lazy as _
from django.views import i18n
from django.views.decorators.cache import never_cache
from django.views.generic import (
    CreateView,
    DetailView,
    FormView,
    TemplateView,
    UpdateView,
    View,
)

from apps.reviews.models import Review

from .deletion import jobs_in_the_way
from .emails import send_verification_email
from .export import export_data
from .forms import (
    AccountDeleteForm,
    AppealForm,
    ConfirmedPasswordResetForm,
    EmployerProfileForm,
    NameAndPhoneForm,
    ResendVerificationForm,
    RoleForm,
    SignupForm,
    WorkerProfileForm,
    WorkerUserForm,
)
from .models import Appeal, SiteSettings, User
from .ratelimit import allow_email_request
from .tokens import email_verification_token

# "apps.accounts.views". Ids only, never an email or other personal data (#124).
logger = logging.getLogger(__name__)

# How long /blocked/ knows who typed the right password (#45, moderation.md D25).
BLOCKED_MARK_TIME = datetime.timedelta(minutes=15)


def mark_blocked(request, user):
    """Remember in the session that `user`, blocked, typed the right password (D16).

    The user is not logged in: the mark only lets /blocked/ show their reason and form.
    """
    until = timezone.now() + BLOCKED_MARK_TIME
    request.session["blocked_user"] = {"id": user.pk, "until": until.isoformat()}


def marked_blocked_user(request):
    """The user of the session's mark, while it lasts and they are blocked; else None."""
    mark = request.session.get("blocked_user")
    if mark is None or datetime.datetime.fromisoformat(mark["until"]) < timezone.now():
        return None
    return User.objects.filter(pk=mark["id"], blocked_at__isnull=False).first()


class LoginView(auth_views.LoginView):
    """Django's login, but each role lands on its own page: an employer on "My jobs" (#20,
    docs/specs/my-jobs.md D4), a worker on "My applications" (#38, reviews.md R15, D16).

    Django asks get_default_redirect_url() only when there is no safe `?next=` address, so
    a `?next=` still wins. After a successful login request.user is the new user.
    """

    @override
    def form_invalid(self, form):
        """A blocked user with the right password goes to /blocked/ (#45, D16)."""
        if form.blocked_user is not None:
            mark_blocked(self.request, form.blocked_user)
            return redirect("blocked")
        return super().form_invalid(form)

    @override
    def get_default_redirect_url(self):
        """The role's own page; LOGIN_REDIRECT_URL (the home page) without a role yet."""
        landing_pages = {
            User.Role.EMPLOYER: "my_jobs",
            User.Role.WORKER: "my_applications",
        }
        url_name = landing_pages.get(self.request.user.role)
        if url_name:
            return reverse(url_name)
        return super().get_default_redirect_url()


@method_decorator(never_cache, name="dispatch")  # one person's reason: never cached
class BlockedView(View):
    """/blocked/: the reason of the block and the appeal (#45, moderation.md D16, D17).

    Only with the session mark of the login (D16, D25); without it, the login page. The
    form until the user appeals once per block, then "sent on …" and the answer (D17).
    After "Accepted" the user is no longer blocked, the mark names nobody: they log in.
    """

    template_name = "registration/blocked.html"

    @override
    def dispatch(self, request, *args, **kwargs):
        """Find the marked user first; nobody marked goes to the login page."""
        self.blocked_user = marked_blocked_user(request)
        if self.blocked_user is None:
            return redirect("login")
        return super().dispatch(request, *args, **kwargs)

    def get(self, request):
        """The reason, and the form or the appeal already sent (the template picks)."""
        return self.page(AppealForm())

    def post(self, request):
        """Save the appeal once per block; with errors, the page again."""
        user = self.blocked_user
        if not user.can_appeal():  # a second tab or a double tap (D17)
            return redirect("blocked")
        form = AppealForm(request.POST)
        if not form.is_valid():
            return self.page(form)
        Appeal.objects.create(user=user, text=form.cleaned_data["text"])
        logger.info("Block appealed: user_id=%s", user.pk)
        return redirect("blocked")

    def page(self, form):
        """The page with `form`, shown only while there is no appeal."""
        user = self.blocked_user
        context = {"blocked_user": user, "appeal": user.block_appeal(), "form": form}
        return render(self.request, self.template_name, context)


class RegisterView(CreateView):
    """Show the signup form; on success save an inactive user and email them the link (#81).

    docs/specs/email-verification.md R1. The account works after the link is opened
    (VerifyEmailView).
    """

    form_class = SignupForm
    template_name = "registration/register.html"
    success_url = reverse_lazy("register_done")

    @override
    def dispatch(self, request, *args, **kwargs):
        """A logged-in user has an account already: send them to the home page."""
        if request.user.is_authenticated:
            return redirect("home")
        return super().dispatch(request, *args, **kwargs)

    @override
    def form_valid(self, form):
        """Save the new user inactive, send the link, remember the address for the next page.

        With the demo switch off (R14) the user is active and logged in at once, as before
        #81, and gets no email.
        """
        required = (
            SiteSettings.load().email_verification_required
        )  # read each time (D13)
        form.instance.is_active = not required  # inactive until the link is opened (R1)
        # The language the guest is using now, so the first login keeps it (#29, D9).
        form.instance.preferred_language = translation.get_language()
        response = super().form_valid(form)  # saves the user into self.object
        logger.info("User registered: user_id=%s", self.object.pk)
        if not required:
            login(self.request, self.object)
            messages.success(
                self.request, _("Welcome to BauHelfer! Your account is ready.")
            )
            return redirect("role_select")  # onboarding: choose a role first (#10)
        send_verification_email(self.request, self.object)
        # For "We sent a link to …" on the next page (R2, D7); the session is per browser.
        self.request.session["signup_email"] = self.object.email
        return response


class RegisterDoneView(TemplateView):
    """ "Check your email": names the address the link went to (#81, R2)."""

    template_name = "registration/register_done.html"

    @override
    def get_context_data(self, **kwargs):
        """The address from the signup in this browser; None if the page is opened alone."""
        context = super().get_context_data(**kwargs)
        context["email"] = self.request.session.get("signup_email")
        return context


class VerifyEmailView(View):
    """The link from the email: GET shows a button, POST confirms and logs in (#81, R5).

    The link holds the user id (base64) and the token; GET changes nothing, as mail
    scanners open links too (D6).
    """

    template_name = "registration/verify_email.html"

    def get_user(self, uidb64, token):
        """The user the link was made for, or None for a wrong, used or expired link.

        None for a blocked user too: the link must not make the account active again (#45,
        moderation.md D8).
        """
        try:
            user = User.objects.get(pk=urlsafe_base64_decode(uidb64).decode())
        # Not base64, not a number, no such user: all mean a made-up link.
        except (
            ValueError,
            TypeError,
            OverflowError,
            ValidationError,
            User.DoesNotExist,
        ):
            return None
        if user.is_blocked or not email_verification_token.check_token(user, token):
            return None
        return user

    def get(self, request, uidb64, token):
        """Show the "Confirm email" button, or the "link is not valid" text."""
        user = self.get_user(uidb64, token)
        return render(request, self.template_name, {"validlink": user is not None})

    def post(self, request, uidb64, token):
        """Confirm the address, activate the account, log in, go to the role choice."""
        user = self.get_user(uidb64, token)
        if user is None:
            return render(request, self.template_name, {"validlink": False})
        user.is_active = True
        user.email_verified_at = timezone.now()  # also uses the link up (tokens.py)
        user.save(update_fields=["is_active", "email_verified_at"])
        login(request, user)
        logger.info("Email confirmed: user_id=%s", user.pk)
        messages.success(request, _("Your email is confirmed. Welcome to BauHelfer!"))
        return redirect("role_select")  # onboarding: choose a role first (#10)


class EmailRequestLimitMixin:
    """Refuse a form that sends an email when the address or the IP asked too often (#91).

    docs/specs/rate-limits.md R8: the same message for every address, so it tells nothing
    about which ones have an account; nothing is sent.
    """

    too_many_requests = _("Too many requests. Please try again in 15 minutes.")

    @override
    def form_valid(self, form):
        """Count the request; show the form again with the message when over the limit."""
        if not allow_email_request(self.request, form.cleaned_data["email"]):
            form.add_error(None, self.too_many_requests)
            return self.form_invalid(form)
        return super().form_valid(form)


class PasswordResetView(EmailRequestLimitMixin, auth_views.PasswordResetView):
    """Django's "Reset password" page, limited like login (#91, R8)."""

    # Only to confirmed addresses (#27, docs/specs/notifications.md D13).
    form_class = ConfirmedPasswordResetForm
    # .txt, not .html: an email is not a page and does not extend base.html.
    email_template_name = "registration/password_reset_email.txt"


class ResendVerificationView(EmailRequestLimitMixin, FormView):
    """ "Send the link again": the same answer for every address (#81, R8, R9).

    As password reset: the next page never tells whether an email went out, so the form
    does not show which addresses are registered, confirmed or in the 10-minute pause.
    """

    form_class = ResendVerificationForm
    template_name = "registration/verify_email_resend.html"
    success_url = reverse_lazy("verify_email_resend_done")

    @override
    def form_valid(self, form):
        """Send a new link if the account may get one (R9); go on to the same page anyway."""
        try:
            user = User.objects.get_by_natural_key(form.cleaned_data["email"])
        except User.DoesNotExist:
            pass
        else:
            if user.can_get_verification_email():
                send_verification_email(self.request, user)
        return super().form_valid(form)


class RoleSelectView(LoginRequiredMixin, UpdateView):
    """Onboarding: choose "I need workers" or "I am looking for work", once (#10).

    OnboardingMiddleware sends every user without a role here.
    """

    form_class = RoleForm
    template_name = "accounts/role_select.html"

    @override
    def dispatch(self, request, *args, **kwargs):
        """The role is chosen once: with a role, GET and POST both go to the profile."""
        if request.user.is_authenticated and request.user.role:
            return redirect(request.user.get_profile_url())
        return super().dispatch(request, *args, **kwargs)

    @override
    def get_object(self, queryset=None):
        """The form always edits the logged-in user, never a user from the URL."""
        return self.request.user

    @override
    def get_success_url(self):
        """After choosing, go on to the profile form of the new role."""
        return self.object.get_profile_url()


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Pages of one role: guests go to login, other logged-in users get 403 (#11 spec D7).

    Subclasses set `role`.
    """

    role = None

    @override
    def test_func(self):
        """Runs after the login check, so request.user is a real user here."""
        return self.request.user.role == self.role


class ProfileView(RoleRequiredMixin, TemplateView):
    """The user's own profile, read-only, with an "Edit" button.

    Always the logged-in user's profile: there is no id in the URL to change.
    Subclasses set `role`, `template_name`, `profile_name` (the related_name on User)
    and `edit_url_name`.
    """

    profile_name = None
    edit_url_name = None

    @override
    def get(self, request, *args, **kwargs):
        """No profile yet: there is nothing to show, so go straight to the form."""
        if not hasattr(request.user, self.profile_name):
            return redirect(self.edit_url_name)
        return super().get(request, *args, **kwargs)

    @override
    def get_context_data(self, **kwargs):
        """Give the template the profile as `profile` and the user's `rating` (#39)."""
        context = super().get_context_data(**kwargs)
        context["profile"] = getattr(self.request.user, self.profile_name)
        context["rating"] = Review.objects.rating_of(self.request.user)
        context["reviews"] = Review.objects.latest_about(self.request.user)
        return context


class ProfileEditView(RoleRequiredMixin, View):
    """Create or edit the user's own profile: two forms in one <form>.

    `user_form_class` changes the User, `profile_form_class` the profile.
    Subclasses set `role`, `template_name`, `profile_form_class`, `profile_name`
    and `success_url_name`, and may change `user_form_class`.
    """

    template_name = None
    user_form_class = NameAndPhoneForm
    profile_form_class = None
    profile_name = None
    success_url_name = None

    def get_forms(self, data=None):
        """Both forms for the logged-in user; without data they show the saved values."""
        user = self.request.user
        profile = getattr(user, self.profile_name, None)  # None until the first save
        return (
            self.user_form_class(data, instance=user),
            self.profile_form_class(data, instance=profile),
        )

    def get(self, request):
        """Show the forms."""
        user_form, profile_form = self.get_forms()
        return self.show(user_form, profile_form)

    def post(self, request):
        """Save both forms if both are valid; otherwise show them again with errors."""
        user_form, profile_form = self.get_forms(request.POST)
        # A list, not "and": both forms are validated here, in one place. (With "and" the
        # second form would still show its errors: form.errors validates on first use.)
        if all([user_form.is_valid(), profile_form.is_valid()]):
            with transaction.atomic():  # both saves, or none
                user_form.save()
                profile = profile_form.save(commit=False)
                profile.user = request.user
                profile.save()
            messages.success(request, _("Profile saved."))
            return redirect(self.success_url_name)
        return self.show(user_form, profile_form)

    def show(self, user_form, profile_form):
        """Render the page with both forms."""
        return render(
            self.request,
            self.template_name,
            {"user_form": user_form, "profile_form": profile_form},
        )


class WorkerProfileView(ProfileView):
    """The worker's own profile page (#11)."""

    role = User.Role.WORKER
    template_name = "accounts/worker_profile.html"
    profile_name = "worker_profile"
    edit_url_name = "worker_profile_edit"


class WorkerProfileEditView(ProfileEditView):
    """Create or edit the worker profile: team size, skills, languages, status (#11)."""

    role = User.Role.WORKER
    template_name = "accounts/worker_profile_form.html"
    user_form_class = WorkerUserForm  # adds the work-permit checkbox (#13)
    profile_form_class = WorkerProfileForm
    profile_name = "worker_profile"
    success_url_name = "worker_profile"


class WorkerDetailView(RoleRequiredMixin, DetailView):
    """A worker's profile as an employer sees it, without contacts (#23).

    docs/specs/applications-list.md R7, D2, D4, D10. Employers only: guests go to login,
    workers get 403, also for their own id (their page is worker_profile).
    """

    role = User.Role.EMPLOYER
    template_name = "accounts/worker_detail.html"
    context_object_name = "worker"

    @override
    def get_queryset(self):
        """Only workers who applied to one of the logged-in employer's jobs (D2).

        get_object() looks the id from the URL up in here, so anyone else, an employer's id
        or an unknown id gives 404 (D4). distinct(): a worker who applied to two of the
        employer's jobs would be found twice, and get_object() would fail.
        """
        return (
            User.objects.filter(
                worker_profile__isnull=False,
                applications__job__employer=self.request.user,
            )
            .select_related("worker_profile")
            .distinct()
        )

    @override
    def get_context_data(self, **kwargs):
        """Give the shared profile card its `profile` and `rating` (#39)."""
        context = super().get_context_data(**kwargs)
        context["profile"] = self.object.worker_profile
        context["rating"] = Review.objects.rating_of(self.object)
        context["reviews"] = Review.objects.latest_about(self.object)
        return context


class EmployerDetailView(DetailView):
    """An employer's public page: the card, the tag summary and the latest reviews (#39).

    docs/specs/ratings.md R11, D4, D11. No login mixin: it shows what the card on the
    public job page shows, plus the reviews, which never name a worker (D3).
    """

    template_name = "accounts/employer_detail.html"
    context_object_name = "employer"

    @override
    def get_queryset(self):
        """Only employers with a profile: a worker's id or an unknown one gives 404."""
        return User.objects.filter(employer_profile__isnull=False).select_related(
            "employer_profile"
        )

    @override
    def get_context_data(self, **kwargs):
        """Give the shared card its `profile` and `rating`, the list its `reviews`."""
        context = super().get_context_data(**kwargs)
        context["profile"] = self.object.employer_profile
        context["rating"] = Review.objects.rating_of(self.object)
        context["reviews"] = Review.objects.latest_about(self.object)
        return context


class EmployerProfileView(ProfileView):
    """The employer's own profile page (#12)."""

    role = User.Role.EMPLOYER
    template_name = "accounts/employer_profile.html"
    profile_name = "employer_profile"
    edit_url_name = "employer_profile_edit"


class EmployerProfileEditView(ProfileEditView):
    """Create or edit the employer profile: company name and trades (#12)."""

    role = User.Role.EMPLOYER
    template_name = "accounts/employer_profile_form.html"
    profile_form_class = EmployerProfileForm
    profile_name = "employer_profile"
    success_url_name = "employer_profile"


@method_decorator(never_cache, name="dispatch")
class DataExportView(LoginRequiredMixin, View):
    """The user's own data as a JSON file to download (#44, account-deletion.md D2, D9).

    GET only: it changes nothing. never_cache: the file holds personal data, so no
    browser or proxy may keep a copy (Cache-Control: private, no-store).
    """

    def get(self, request):
        response = JsonResponse(
            export_data(request.user),
            # Indented and with ä, ü, я as they are, so it reads in a text editor (D9).
            json_dumps_params={"indent": 2, "ensure_ascii": False},
        )
        name = f"bauhelfer-data-{timezone.localdate().isoformat()}.json"
        # attachment: the browser saves the file instead of showing it.
        response["Content-Disposition"] = f'attachment; filename="{name}"'
        return response


class AccountDeleteView(LoginRequiredMixin, FormView):
    """ "Delete account": what goes, the jobs in the way, the password (#44).

    account-deletion.md D1, D4-D6, D10. GET shows the page; POST with the right password
    deletes the user, and CASCADE takes their profile, jobs, photos and files,
    applications, chats, reviews and translations (D1). While an accepted job is still
    ahead the page lists it instead of the form, and a POST deletes nothing (D6).
    """

    form_class = AccountDeleteForm
    template_name = "accounts/account_delete.html"

    @override
    def get_form_kwargs(self):
        """The form checks the password of the logged-in user."""
        return {"user": self.request.user, **super().get_form_kwargs()}

    @override
    def get_context_data(self, **kwargs):
        """The jobs in the way (D6): the page shows them instead of the form."""
        return super().get_context_data(
            jobs_in_the_way=jobs_in_the_way(self.request.user), **kwargs
        )

    @override
    def form_valid(self, form):
        """Delete the account, log out and go home with a message (D10).

        The jobs are read again: one may have been accepted since the page was opened,
        or the POST was sent by hand.
        """
        user = self.request.user
        if jobs_in_the_way(user):
            return self.render_to_response(self.get_context_data(form=form))
        user_id = user.pk
        logout(self.request)  # ends the session first; `user` stays in memory
        user.delete()
        logger.info("Account deleted: user_id=%s", user_id)
        messages.success(self.request, _("Your account has been deleted."))
        return redirect("home")


class LanguageView(View):
    """The header's language switcher: cookie for everyone, the profile when logged in (#29).

    Django's set_language does the work: it checks the code, sets the language cookie and
    redirects to `next` only if it is on our site. We only add saving the choice in
    preferred_language (i18n.md R4, D8). A GET gets 405: only post() is defined.
    """

    def post(self, request):
        """Remember the chosen language and go back to the page the user came from."""
        response = i18n.set_language(request)
        code = request.POST.get("language")
        if request.user.is_authenticated and code in dict(settings.LANGUAGES):
            request.user.preferred_language = code
            request.user.save(update_fields=["preferred_language"])
        return response
