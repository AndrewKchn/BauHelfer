"""Admin pages for jobs."""

from typing import override

from django.contrib import admin

from apps.accounts.admin import JobAppealInline

from .forms import JobPhotoForm
from .models import Job, JobPhoto


class JobPhotoInline(admin.TabularInline):
    """The job's photos on its admin page: see, add, delete (#64, job-photos.md D9).

    The form runs prepare_photo(), so a photo added here is checked and stripped like any
    other. At most Job.MAX_PHOTOS photos per job (D6).
    """

    model = JobPhoto
    form = JobPhotoForm
    max_num = Job.MAX_PHOTOS  # the page shows no more rows than this
    extra = 1  # one empty row for a new photo

    @override
    def get_formset(self, request, obj=None, **kwargs):
        """Also refuse more than max_num photos when the form is sent, not only hide rows.

        max_num alone only limits the rows on the page; a request made by hand could still
        send more (found by test_admin_refuses_a_sixth_photo).
        """
        return super().get_formset(request, obj, validate_max=True, **kwargs)


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    """The job list, add, change and delete pages in /admin/ (#15), with photos (#64)
    and appeals (#45)."""

    # The employer is shown by their email (#45, moderation.md D28). Django loads it in the
    # same query as the jobs, as it does for every foreign key in list_display.
    list_display = (
        "__str__",
        "employer",
        "place",
        "workers_needed",
        "hourly_rate",
        "status",
    )
    list_filter = ("status", "place", "job_type")
    # All jobs of one employer, or all jobs at one address (#45, moderation.md D29). Not the
    # description: it is read in 7 languages, but only its original could be searched.
    search_fields = ("employer__email", "address")
    inlines = (JobPhotoInline, JobAppealInline)

    @override
    def get_readonly_fields(self, request, obj=None):
        """The removal's time is set by save_model() (#45, moderation.md D24)."""
        return [*super().get_readonly_fields(request, obj), "removed_at"]

    @override
    def save_model(self, request, obj, form, change):
        """Save the page; a newly chosen reason removes the job, a cleared one brings it
        back (#45, D20, D22), as the block reason of a user (D12).

        Saving with the same reason changes nothing, so the removal's time stays. Admin's
        history records the change of the reason.
        """
        super().save_model(request, obj, form, change)
        if "removed_reason" not in form.changed_data:
            return
        if obj.removed_reason:
            obj.remove(obj.removed_reason)
        else:
            obj.restore()
