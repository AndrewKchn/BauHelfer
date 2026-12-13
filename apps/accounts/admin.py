"""Admin pages for user accounts."""

from typing import override

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

from .forms import (
    EmployerProfileForm,
    UserAdminChangeForm,
    UserAdminCreationForm,
    WorkerProfileForm,
)
from .models import Appeal, EmployerProfile, SiteSettings, User, WorkerProfile


class WorkerProfileInline(admin.StackedInline):
    """The worker profile, edited right on the user's admin page (#11)."""

    model = WorkerProfile
    form = WorkerProfileForm  # checkboxes for skills and languages, as on the site


class EmployerProfileInline(admin.StackedInline):
    """The employer profile, edited right on the user's admin page (#12)."""

    model = EmployerProfile
    form = EmployerProfileForm  # checkboxes for trades, as on the site


class AppealInline(admin.TabularInline):
    """A user's or a job's appeals on its admin page, to read only (#45, D23).

    The decision is made on the appeal's own page: the link opens it.
    """

    model = Appeal
    fk_name = "user"  # Appeal has two links to User; this one is the author
    fields = ("sent_at", "job", "text", "decision", "answer")
    readonly_fields = fields
    extra = 0
    show_change_link = True

    @override
    def has_add_permission(self, request, obj=None):
        """Only users send appeals."""
        return False

    @override
    def has_delete_permission(self, request, obj=None):
        """An appeal stays as a record of the decision."""
        return False


class JobAppealInline(AppealInline):
    """The same list on a job's admin page (#45, D23)."""

    fk_name = "job"
    fields = ("sent_at", "user", "text", "decision", "answer")
    readonly_fields = fields


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Django's user admin, adapted to email login and BauHelfer fields."""

    form = UserAdminChangeForm
    add_form = UserAdminCreationForm

    # Who is blocked and why, at a glance (#45, moderation.md D27): "is_active" also means
    # "address not confirmed yet" (#81), so it cannot tell the blocked ones apart.
    list_display = (
        "email",
        "blocked",
        "name",
        "role",
        "preferred_language",
        "is_staff",
    )
    list_filter = (
        "role",
        "preferred_language",
        "is_staff",
        "is_active",
        "blocked_reason",
    )
    search_fields = ("email", "name", "phone")
    ordering = ("email",)

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            _("Profile"),
            {
                "fields": (
                    "name",
                    "phone",
                    "role",
                    "preferred_language",
                    "work_permit_confirmed_at",
                )
            },
        ),
        # A superuser can confirm an address by hand, e.g. for the demo accounts (#27, R22).
        (_("Emails"), {"fields": ("email_verified_at", "email_notifications")}),
        (
            _("Permissions"),
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        (_("Important dates"), {"fields": ("last_login", "date_joined")}),
        # A reason blocks, an empty one unblocks (#45, moderation.md D9, D12).
        (
            _("Block"),
            {"fields": ("blocked_reason", "blocked_note", "blocked_at")},
        ),
    )
    # The "Add user" page: only what is needed to create an account.
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "usable_password", "password1", "password2"),
            },
        ),
    )

    @admin.display(description=_("Blocked"), ordering="blocked_reason")
    def blocked(self, obj):
        """The block reason's label in the user list; empty if not blocked, which the
        list shows as "-"."""
        return obj.get_blocked_reason_display()

    @override
    def get_inlines(self, request, obj):
        """Show the profile of the user's role, only on the page of an existing user."""
        inlines = {
            User.Role.WORKER: [WorkerProfileInline],
            User.Role.EMPLOYER: [EmployerProfileInline],
        }
        if obj is None:
            return []
        # Every user may have appealed a block, whatever the role (#45, D23).
        return [*inlines.get(obj.role, []), AppealInline]

    @override
    def get_readonly_fields(self, request, obj=None):
        """The block's date is set by save_model(); nobody blocks themselves (#45, D15)."""
        readonly = [*super().get_readonly_fields(request, obj), "blocked_at"]
        if obj is not None and obj.pk == request.user.pk:
            readonly.append("blocked_reason")
        return readonly

    @override
    def save_model(self, request, obj, form, change):
        """Save the page; a newly chosen reason blocks, a cleared one unblocks (#45, D12).

        block() also removes the user's open jobs (D10). Saving with the same reason
        changes nothing about the block, so its date stays.
        """
        super().save_model(request, obj, form, change)
        if "blocked_reason" not in form.changed_data:
            return
        if obj.blocked_reason:
            obj.block(obj.blocked_reason)
        else:
            obj.unblock()


@admin.register(Appeal)
class AppealAdmin(admin.ModelAdmin):
    """The moderators' list of appeals: the waiting ones first, oldest first (#45, D23).

    A moderator chooses the decision and writes the answer; saving runs decide(), which
    unblocks or brings the job back on "accepted" (D19, D22). Users' words are read-only,
    and a decided appeal is not decided again (D17).
    """

    list_display = ("user", "job", "sent_at", "decision")
    list_filter = ("decision",)
    ordering = ("decision", "sent_at")  # "" (waiting) sorts before the decisions
    fields = (
        "user",
        "job",
        "text",
        "sent_at",
        "decision",
        "answer",
        "decided_by",
        "decided_at",
    )

    @override
    def get_readonly_fields(self, request, obj=None):
        """All but the decision and the answer, and those too once decided."""
        readonly = ["user", "job", "text", "sent_at", "decided_by", "decided_at"]
        if obj is not None and obj.decision:
            readonly += ["decision", "answer"]
        return readonly

    @override
    def has_add_permission(self, request):
        """Only users send appeals."""
        return False

    @override
    def save_model(self, request, obj, form, change):
        """A newly chosen decision is made by decide(), as this moderator (D19)."""
        if "decision" in form.changed_data and obj.decision:
            obj.decide(obj.decision, obj.answer, request.user)
        else:
            super().save_model(request, obj, form, change)


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    """The demo switch (#81, docs/specs/email-verification.md R15, D14).

    Superusers only, whatever permissions a staff user has: without view or change
    permission admin hides the model and answers 403. One row: no adding a second one,
    no deleting it. Admin's history records every change.
    """

    @override
    def has_view_permission(self, request, obj=None):
        """Only superusers see it."""
        return request.user.is_superuser

    @override
    def has_change_permission(self, request, obj=None):
        """Only superusers change it."""
        return request.user.is_superuser

    @override
    def has_add_permission(self, request):
        """Only the first row may be added; SiteSettings.load() usually creates it."""
        return request.user.is_superuser and not SiteSettings.objects.exists()

    @override
    def has_delete_permission(self, request, obj=None):
        """Nobody deletes it: the next load() would bring back the defaults."""
        return False
