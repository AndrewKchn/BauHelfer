"""Job pages: the public job list (#18) and job page (#19, docs/specs/job-detail.md) with
the apply form (#22, docs/specs/application.md), and the employer pages: post, list own,
edit, cancel (#16, docs/specs/job-form.md), add and delete photos (#64,
docs/specs/job-photos.md). The job page shows its employer the applications (#23,
docs/specs/applications-list.md), who accepts or rejects them (#24,
docs/specs/accept-reject.md). The worker sees their applications on "My applications" and
withdraws them there (#26, docs/specs/my-applications.md). The employer marks a job done
on "My jobs" (#37, docs/specs/job-done.md).
"""

import logging
from typing import override

from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import translation
from django.utils.translation import gettext, ngettext
from django.utils.translation import gettext_lazy as _
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
    View,
)
from django.views.generic.detail import SingleObjectMixin

from apps.accounts.forms import AppealForm
from apps.accounts.models import Appeal, Skill, User
from apps.accounts.views import RoleRequiredMixin
from apps.chat.models import with_has_messages
from apps.reviews.models import NO_RATING, Review
from apps.translations.services import detect_language, forget, translate

from .forms import (
    OUTSIDE_IN_FILTER,
    OUTSIDE_IN_FORM,
    ApplicationForm,
    JobFilterForm,
    JobForm,
    JobPhotosForm,
)
from .models import (
    Application,
    ApplicationStateError,
    Job,
    JobPhoto,
    JobStateError,
    Place,
)
from .notifications import (
    notify_cancelled,
    notify_decision,
    notify_new_application,
    notify_review_request,
)
from .places import POSTCODES, find_places, group_by_place
from .shown_text import description_for, messages_for

# "apps.jobs.views". Ids only, never an email or other personal data (#124).
logger = logging.getLogger(__name__)


class EmployerRequiredMixin(RoleRequiredMixin):
    """Employers only: guests go to login, workers get 403 (spec R10)."""

    role = User.Role.EMPLOYER


class WorkerRequiredMixin(RoleRequiredMixin):
    """Workers only: guests go to login, employers get 403."""

    role = User.Role.WORKER


class OwnOpenJobMixin(EmployerRequiredMixin):
    """The page works on one of the logged-in employer's own open jobs (spec R12, D2, D7).

    get_object() looks the id from the URL up in this queryset only. Another employer's job,
    or a job that is not open, is not in it, so the answer is 404: the page does not even
    tell that such a job exists. A job whose day is over gives 404 too (#37,
    job-done.md R9, D9): the rule of the "Past" tab, which hides the links.
    """

    @override
    def get_queryset(self):
        """Only the logged-in employer's open jobs."""
        return self.request.user.jobs.open()

    @override
    def get_object(self, queryset=None):
        """The job from the URL, unless its day is over."""
        job = super().get_object(queryset)
        if job.is_over:
            raise Http404
        return job


class EmployerProfileRequiredMixin:
    """No company profile yet: send the employer to the profile form first (spec D1).

    Listed after EmployerRequiredMixin, so its dispatch() runs after the login and role
    checks: a guest is sent to login, not to a profile form.
    """

    @override
    def dispatch(self, request, *args, **kwargs):
        """Redirect to the profile form if the employer has no profile; else go on."""
        if not hasattr(request.user, "employer_profile"):
            messages.info(
                request, _("Please fill in your company profile before posting a job.")
            )
            return redirect("employer_profile_edit")
        return super().dispatch(request, *args, **kwargs)


class PlaceSearchView(View):
    """The suggestions under a place search field, asked by HTMX (#41, R14, D17).

    Answers ?q=8136 with an HTML fragment, not a page: one button per place found, then
    "Another place outside the city" for the job form, or "Outside the city" for the job
    list filter (?for=filter, #42, job-map.md R23, D16). For everyone, guests included,
    like the job list (#42, D15); its data are public and it asks no database query.
    """

    def get(self, request):
        """Render the places that match ?q= with their postcodes."""
        places = find_places(request.GET.get("q", ""))
        suggestions = [(place, " ".join(POSTCODES[place])) for place in places]
        in_filter = request.GET.get("for") == "filter"
        return render(
            request,
            "jobs/_place_suggestions.html",
            {
                "suggestions": suggestions,
                "outside": Place.OUTSIDE_MUNICH,
                "outside_label": OUTSIDE_IN_FILTER if in_filter else OUTSIDE_IN_FORM,
            },
        )


class JobCreateView(EmployerRequiredMixin, EmployerProfileRequiredMixin, CreateView):
    """Post a new job (spec R11), then add photos on its edit page (job-photos.md D10)."""

    form_class = JobForm
    template_name = "jobs/job_form.html"

    @override
    def form_valid(self, form):
        """Owner and language come from the login, never from the form (spec R6, D8)."""
        form.instance.employer = self.request.user
        # The language Claude finds in the description (#32, job-translation.md R5, D2);
        # when it cannot tell (an error, the fake translator), the employer's language.
        language = detect_language(form.instance.description)
        if language is None:
            language = self.request.user.preferred_language
        form.instance.original_language = language
        messages.success(self.request, _("Job posted. You can add photos below."))
        response = super().form_valid(form)  # saves the job and redirects
        logger.info(
            "Job created: job_id=%s employer_id=%s",
            self.object.pk,
            self.request.user.pk,
        )
        return response

    @override
    def get_success_url(self):
        """The new job's edit page, scrolled to the photo block (job-photos.md R12, R21)."""
        # Called after the save, so self.object has its id now. The browser jumps to the
        # element with id="photos"; the server never sees the "#photos" part.
        return reverse("job_edit", args=[self.object.pk]) + "#photos"


def add_review_state(applications, user):
    """Give each application what its "Rate" button needs, for `user` (#38, reviews.md
    R10, R11, D11).

    A template cannot call can_review(user) with an argument, so the view asks for it:
    `can_rate` shows the button; `own_review`, the user's review while the 14 days run,
    shows "Rated ★4" instead. Load the applications with prefetch_related("reviews"):
    then this asks no query per application (R12).
    """
    for application in applications:
        application.can_rate = application.can_review(user)
        open_ = application.reviews_open
        application.own_review = application.review_by(user) if open_ else None
    return applications


def tab_groups(items, tabs, labels, tab_of):
    """The groups for templates/_status_tabs.html: one per tab that has items, in order.

    `tabs` gives (key, colour) per tab, the colour it is filled with while active
    (my-applications.md D2, D20); `labels` the name of each key; `tab_of(item)` which tab
    an item is in.
    """
    return [
        {"status": key, "label": labels[key], "colour": colour, "items": group}
        for key, colour in tabs
        if (group := [item for item in items if tab_of(item) == key])
    ]


class MyJobsView(EmployerRequiredMixin, ListView):
    """The employer's own jobs in every status, soonest first (spec R14, D5)."""

    template_name = "jobs/my_jobs.html"
    context_object_name = "jobs"
    # In the order of Job.Status, each in the colour of its status (my-jobs.md D7); then
    # "Past" in grey, as everything finished (#84, branding.md D11; a test checks it).
    tabs = (
        (Job.Status.OPEN, "badge-success"),
        (Job.Status.FILLED, "badge-info"),
        (Job.Status.DONE, "badge-secondary"),
        (Job.Status.CANCELLED, "badge-error"),
        # Yellow: red is "Cancelled" already (#45, moderation.md D4).
        (Job.Status.REMOVED, "badge-warning"),
        ("past", "badge-secondary"),
    )

    @override
    def get_queryset(self):
        """Only the logged-in employer's jobs, each with its number of applications.

        with_workers_found(): "Mark as done" asks how many were accepted, from the same
        query (#37 R5). "applications__reviews": "Rate the workers" asks each application
        whether it can be reviewed, two more queries for all cards (#38 R11a, R12).
        """
        return (
            self.request.user.jobs.annotate(applications_count=Count("applications"))
            .with_workers_found()
            .prefetch_related("photos", "applications__reviews")
            .order_by("date", "start_time", "pk")
        )

    @override
    def get_context_data(self, **kwargs):
        """One tab per status that has jobs, in the order of Job.Status (Job.tab).

        Jobs that are over go to the end of their tab, as on "My applications"
        (my-applications.md D21): yesterday's filled job after tomorrow's.
        """
        context = super().get_context_data(**kwargs)
        jobs = sorted(context["jobs"], key=lambda job: job.is_over)
        labels = dict(Job.Status.choices, past=_("Past"))
        context["groups"] = tab_groups(jobs, self.tabs, labels, lambda job: job.tab)
        return context


class MyApplicationsView(WorkerRequiredMixin, ListView):
    """The worker's own applications in tabs, soonest job first (#26,
    docs/specs/my-applications.md R3, R4)."""

    template_name = "jobs/my_applications.html"
    context_object_name = "applications"
    # What the worker has to act on first, then what waits, then what is closed (D12); in
    # the colours of the application status badges, "Withdrawn" and "Past" grey (D20;
    # #84, branding.md D11: only the five status colours, a test checks it).
    tabs = (
        (Application.Status.ACCEPTED, "badge-success"),
        # The next step of an accepted one, in the colour of the done jobs (#37 R7, D6).
        ("done", "badge-secondary"),
        (Application.Status.PENDING, "badge-warning"),
        (Application.Status.CLOSED, "badge-info"),
        (Application.Status.REJECTED, "badge-error"),
        (Application.Status.CANCELLED, "badge-secondary"),
        # The job's own status, yellow as on "My jobs" (#45, moderation.md D7).
        (Job.Status.REMOVED, "badge-warning"),
        (Application.Status.WITHDRAWN, "badge-secondary"),
        ("past", "badge-secondary"),
    )

    @override
    def get_queryset(self):
        """Only the logged-in worker's applications, each with its job and employer.

        select_related: the job and the employer in the same query; prefetch_related: the
        photos of all jobs in one more. Two queries however many cards (D11, D13).
        """
        # "reviews": the "Rate the employer" buttons, one query more (#38 R10, R12).
        # with_has_messages(): the "Chat" links in the same query (#35, chat.md R11).
        return with_has_messages(
            self.request.user.applications.select_related("job__employer")
            .prefetch_related("job__photos", "reviews")
            .order_by("job__date", "job__start_time", "job__pk")
        )

    @override
    def get_context_data(self, **kwargs):
        """One tab per group that has applications (Application.tab, R2).

        Jobs that are over go to the end of their tab, the rest stays soonest first (R4,
        D21): an accepted worker looks for tomorrow's job, not yesterday's. sorted() keeps
        the order of the items it finds equal.
        """
        context = super().get_context_data(**kwargs)
        applications = sorted(
            add_review_state(context["applications"], self.request.user),
            key=lambda application: application.job.is_over,
        )
        labels = dict(
            Application.Status.choices,
            done=_("Done"),
            past=_("Past"),
            removed=Job.Status.REMOVED.label,  # the employer's word, no new string (D7)
        )
        context["groups"] = tab_groups(
            applications, self.tabs, labels, lambda application: application.tab
        )
        return context


class JobEditView(OwnOpenJobMixin, UpdateView):
    """Change one of the employer's own open jobs (spec R12)."""

    form_class = JobForm
    template_name = "jobs/job_form.html"
    success_url = reverse_lazy("my_jobs")

    @override
    def form_valid(self, form):
        """Save the changes and say so; a new description gets its language found again.

        Only a changed description (job-translation.md R5, R6, D11): no call for a new rate
        or date. Its old translations are forgotten, they contain the old text (D12).
        """
        if "description" in form.changed_data:
            forget(form.initial["description"])
            language = detect_language(form.instance.description)
            if language is not None:  # None: cannot tell, keep the language it had
                form.instance.original_language = language
        messages.success(self.request, _("Job saved."))
        return super().form_valid(form)

    @override
    def get_context_data(self, **kwargs):
        """Add the photo block: the job's photos and the empty upload form (job-photos R14)."""
        context = super().get_context_data(**kwargs)
        context["photos"] = self.object.photos.all()
        context["photo_form"] = JobPhotosForm(job=self.object)
        context["max_photos"] = Job.MAX_PHOTOS
        return context


class JobPhotoAddView(OwnOpenJobMixin, SingleObjectMixin, View):
    """POST: add the chosen photos to one of the employer's own open jobs (job-photos R16).

    Only POST (a GET gives 405). Success and errors both go back to the edit page as a
    message (D18): the edit page draws itself, this view does not rebuild it.
    """

    def post(self, request, *args, **kwargs):
        """Save all photos or none, say what happened, go back to the edit page."""
        job = self.get_object()  # 404 unless it is the employer's own open job
        form = JobPhotosForm(files=request.FILES, job=job)
        if form.is_valid():
            count = len(form.save())
            messages.success(
                request,
                ngettext("%(count)d photo added.", "%(count)d photos added.", count)
                % {"count": count},
            )
        else:
            for error in form.errors["photos"]:
                messages.error(request, error)
        return redirect("job_edit", pk=job.pk)


class JobPhotoDeleteView(EmployerRequiredMixin, SuccessMessageMixin, DeleteView):
    """POST: delete one photo of the employer's own open job at once (job-photos R17, D19).

    Django's DeleteView deletes on POST; GET would show a confirmation page, which we do
    not want, so only POST is allowed (GET gives 405). The file goes by the post_delete
    signal (R7).
    """

    http_method_names = ("post",)
    success_message = _("Photo deleted.")

    @override
    def get_queryset(self):
        """Only photos of the logged-in employer's open jobs; any other id gives 404."""
        return JobPhoto.objects.filter(job__in=self.request.user.jobs.open())

    @override
    def get_object(self, queryset=None):
        """The photo from the URL, unless its job's day is over (#37 R9, D9)."""
        photo = super().get_object(queryset)
        if photo.job.is_over:
            raise Http404
        return photo

    @override
    def get_success_url(self):
        """Back to the job's edit page."""
        return reverse("job_edit", args=[self.object.job_id])


class JobCancelView(OwnOpenJobMixin, DetailView):
    """GET asks "cancel this job?", POST cancels it (spec R13, D6).

    Cancelling changes the status and keeps the row: the job stays in "My jobs", and the
    applications to it (#22) keep their job. Its accepted workers are cancelled too, so
    they no longer see the contacts (#25, contacts.md D3), and each gets an email (#37,
    job-done.md R13, D10). A filled job can be cancelled too (#37 R10, R11).
    """

    template_name = "jobs/job_confirm_cancel.html"
    context_object_name = "job"

    @override
    def get_queryset(self):
        """The logged-in employer's open and filled jobs (the mixin: open only)."""
        return self.request.user.jobs.filter(
            status__in=(Job.Status.OPEN, Job.Status.FILLED)
        )

    def post(self, request, *args, **kwargs):
        """Mark the job cancelled and go back to "My jobs"."""
        job = self.get_object()  # 404 unless it is the employer's own open job
        try:
            cancelled = job.cancel()
        except JobStateError:
            # Another tab cancelled it a moment earlier: the same 404 as get_object().
            raise Http404 from None
        logger.info("Job cancelled: job_id=%s employer_id=%s", job.pk, request.user.pk)
        # After the change is saved, as the emails of #27 (notifications.md D5).
        for application in cancelled:
            notify_cancelled(request, application)
        messages.success(request, _("Job cancelled."))
        return redirect("my_jobs")


class JobDoneView(EmployerRequiredMixin, SingleObjectMixin, View):
    """POST: the employer marks a finished job done (#37, job-done.md R3).

    Only POST: a link could be followed by a browser or a preview by itself (GET gives
    405). The button is on "My jobs" and asks first (D4).
    """

    http_method_names = ("post",)

    @override
    def get_queryset(self):
        """Only the logged-in employer's jobs; another employer's job gives 404."""
        return self.request.user.jobs.all()

    def post(self, request, *args, **kwargs):
        """Mark the job done and go back to "My jobs"."""
        job = self.get_object()
        try:
            job.mark_done()
        except JobStateError:
            # Not over yet, nobody accepted, or no longer open or filled: as JobCancelView.
            raise Http404 from None
        logger.info("Job done: job_id=%s employer_id=%s", job.pk, request.user.pk)
        # Each accepted worker gets the link to rate the employer, after the save (#38,
        # reviews.md R13, D5, D14); a failed email never undoes "done".
        accepted = job.applications.filter(status=Application.Status.ACCEPTED)
        for application in accepted.select_related("worker"):
            notify_review_request(request, application)
        messages.success(request, _("Job marked as done."))
        return redirect("my_jobs")


class LandingView(TemplateView):
    """The landing page at / for guests (#84, branding.md D2, D23).

    A logged-in user came for the jobs: a temporary redirect (302, D26) sends them on to the
    job list, so the browser does not remember it and a guest after logout gets this page.
    """

    template_name = "jobs/landing.html"

    @override
    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("home")  # the job list at /jobs/ (D24)
        return super().get(request, *args, **kwargs)

    @override
    def get_context_data(self, **kwargs):
        # The 10 job types as links to the filtered job list (D25).
        return super().get_context_data(**kwargs) | {"job_types": Skill.choices}


def map_context(filter_form, jobs):
    """The groups by place and the data the map's script reads, for these jobs (#191, R23).

    Shared by the map page (all found jobs) and the list (its page's jobs, job-map.md D21).
    """
    groups, without_point = group_by_place(jobs)
    return {
        "groups": groups,
        "without_point": without_point,
        # Read by the script through json_script: one marker per group, and the
        # worker's rounded point (R14). Texts and links stay in the template.
        "map_data": {
            "places": [
                {
                    "id": group.place.value,
                    "name": str(group.place.label),
                    "at": group.point,
                    "count": len(group.jobs),
                }
                for group in groups
            ],
            "you": filter_form.cleaned_data.get("near"),
            # In the data, not in the script's text: json_script escapes it.
            "you_label": gettext("You"),
        },
    }


class JobListView(ListView):
    """The job list at /jobs/: open jobs that have not started yet, for everyone (#18, R1-R4).

    No login mixin: guests see the list too (spec D1).
    """

    template_name = "jobs/job_list.html"
    context_object_name = "jobs"
    # ListView reads ?page= and puts only that page's jobs into "jobs"; a page number that
    # does not exist gives 404 (spec R5, D3).
    paginate_by = 20

    @override
    def get_queryset(self):
        """Open jobs that have not started yet, soonest first, narrowed by the filters."""
        # Kept on the view for get_context_data(), which ListView calls after this method.
        # A new view object is made for every request, so one visitor's filters stay theirs.
        self.filter_form = JobFilterForm(self.request.GET)
        # prefetch_related: the photos of all jobs on the page in one more query, not one
        # query per card (job-photos.md R30, D28).
        # with_workers_found(): "Needs 1 worker" counts only the free places, from the same
        # query (accept-reject.md R14, R16).
        jobs = (
            Job.objects.open()
            .upcoming()
            .with_workers_found()
            # pk last: jobs at the same time keep one order, so no job stands on two
            # pages and none on no page (#179); the map, "My jobs" and "My applications" too.
            .order_by("date", "start_time", "pk")
            .prefetch_related("photos")
        )
        return self.filter_form.filter(jobs)

    @override
    def get_context_data(self, **kwargs):
        """Add the filter form to what ListView gives the template (jobs, page_obj, ...)."""
        context = super().get_context_data(**kwargs)
        context["filter_form"] = self.filter_form
        # "· 1.2 km" on each card of this page, None without "Near me" (#42, R6, D7).
        for job in context["jobs"]:
            job.distance_km = self.filter_form.distance_of(job.place)
        # The map next to the list from 1366 px shows this page's jobs (#191, D21).
        context.update(map_context(self.filter_form, list(context["jobs"])))
        return context


class JobMapView(TemplateView):
    """The open jobs on a map, one marker per place (#42, docs/specs/job-map.md R10-R16).

    For everyone, guests included, like the list (job-list.md D1). The same filters as the
    list (JobFilterForm, D2), but all jobs at once, no pages: at most 69 markers.
    """

    template_name = "jobs/job_map.html"

    @override
    def get_context_data(self, **kwargs):
        """The filters, the groups of jobs by place, and the data the map's script reads."""
        context = super().get_context_data(**kwargs)
        filter_form = JobFilterForm(self.request.GET)
        # The list's jobs without its photos and "workers found": the popup shows neither.
        jobs = list(
            filter_form.filter(
                Job.objects.open().upcoming().order_by("date", "start_time", "pk")
            )
        )
        for job in jobs:
            job.distance_km = filter_form.distance_of(job.place)  # in the popup (D7)
        context.update(
            filter_form=filter_form,
            jobs_count=len(jobs),
            **map_context(filter_form, jobs),
        )
        return context


class JobDetailView(DetailView):
    """One job with everything about it, for everyone, in any status (#19, spec R1-R8, D1).

    No login mixin: guests see the page too. The address is shown only to the job's own
    employer (D4) and, since #25, to a worker whose application shows contacts.
    """

    template_name = "jobs/job_detail.html"
    context_object_name = "job"
    # The employer and their profile come in the same query as the job (spec R12): the page
    # shows both, and without this each would cost a query of its own. The photos are one
    # more query, made by the template (R19).
    # with_workers_found(): "1 of 3 workers found" and the places left, in the same query
    # (accept-reject.md R12, R16).
    queryset = Job.objects.select_related(
        "employer__employer_profile"
    ).with_workers_found()

    @override
    def get_queryset(self):
        """Every job, but a removed one only for its employer and applicants (#45, D2).

        Anyone else gets 404, as for a job that does not exist.
        """
        return super().get_queryset().visible_to(self.request.user)

    @override
    def get_context_data(self, **kwargs):
        """Add who looks: the owner sees the address, "Edit" and the applications, a worker
        the apply part."""
        context = super().get_context_data(**kwargs)
        user = self.request.user
        job = self.object
        is_owner = user == job.employer
        context["is_owner"] = is_owner
        application = None
        if is_owner:
            # Only for the owner (applications-list.md D16): a guest's page keeps its 2
            # queries. select_related: each application's worker and profile come in the
            # same query, so 10 applications cost one query, not 21 (D7). The skills are an
            # array in the profile row and need no query of their own. Newest first (D5).
            # Each message in the employer's language, the cached ones in one query (#33,
            # application-translation.md R10, R11, D2).
            # ?original=<id> is the "Show original" link of one message (R16, D8);
            # ?translate=<id> the request HTMX makes for one pending message (#171,
            # translation-loading.md R10, D10).
            # prefetch_related("reviews"): the "Rate" buttons of a done job in one more
            # query, however many workers (#38 R11, R12).
            # with_has_messages(): the "Chat" links in the same query (#35, chat.md R11).
            applications = messages_for(
                with_has_messages(
                    job.applications.select_related("worker__worker_profile")
                    .prefetch_related("reviews")
                    .order_by("-created_at")
                ),
                translation.get_language(),
                original_id=query_id(self.request, "original"),
                translate_id=query_id(self.request, "translate"),
            )
            context["applications"] = add_review_state(applications, user)
            # Each worker's rating, all of them in one query (#39, ratings.md R6, D8).
            ratings = Review.objects.worker_ratings([a.worker_id for a in applications])
            for each in applications:
                each.worker_rating = ratings.get(each.worker_id, NO_RATING)
            # The template picks "Accept 2" or "Accept 1 of 2" and the "fills the job"
            # warning with it (accept-reject.md R7, R8); loaded with the job, no query.
            context["places_left"] = job.places_left
            # A removed job: its reason and the appeal, for its employer only (#45,
            # moderation.md D22, D26). JobAppealView passes in a form with its errors.
            if job.status == Job.Status.REMOVED:
                context["removal_appeal"] = job.removal_appeal()
                context.setdefault(
                    "appeal_form", AppealForm() if job.can_appeal() else None
                )
        else:
            # The employer card's rating, for everyone but the owner, who sees the
            # applications instead (#39, ratings.md R5): one query more.
            context["employer_rating"] = Review.objects.rating_of(job.employer)
        # Only for workers: a guest's page keeps its queries (application.md AC11).
        if user.is_authenticated and user.role == User.Role.WORKER:
            # Their application, also when the job is closed now (D7); None if there is none.
            application = job.applications.filter(worker=user).first()
            context["application"] = application
            # Whether the job takes applications is checked by the template, around the form.
            if application is None and user.can_apply():
                # JobApplyView passes in the form with its errors; otherwise an empty one.
                context.setdefault("apply_form", ApplicationForm(job=job, worker=user))
        # Decided here, not in the template (job-detail.md D4): the owner, and an accepted
        # worker until the day of the job is over (contacts.md R3, D5).
        show_address = is_owner or bool(application and application.shows_contacts)
        context["show_address"] = show_address
        # The original or the translation, by who reads in which language (#32, R7, R8);
        # ?original=1 is the "Show original" link (R12). Without ?translate=1 only the
        # cache is read, so the page never waits for Claude; the "Translating…" card then
        # loads the page with it (#171, translation-loading.md R4, D1).
        context["description"] = description_for(
            job,
            translation.get_language(),
            is_owner=is_owner,
            show_original="original" in self.request.GET,
            translate_now="translate" in self.request.GET,
        )
        # "Shown after the employer accepts you" only to someone who can still be accepted
        # (R6, D8): not to a rejected or cancelled worker, nor after the job.
        context["address_hint"] = not show_address and (
            application is None
            or application.status
            in (Application.Status.PENDING, Application.Status.CLOSED)
        )
        return context


def query_id(request, name):
    """The id in ?<name>=, or None: ?original=<id> is the "Show original" of an application
    on the job page (#33, R16) or of a message in the chat (#36, chat-translation.md R12);
    ?translate=<id> the request HTMX makes for one pending message (#171,
    translation-loading.md R10).

    Anything that is not a number is ignored: the page is shown as without it (AC12). An id
    of another job's application, or of another chat's message, matches nothing on the
    page, so it changes nothing.
    """
    value = request.GET.get(name, "")
    return int(value) if value.isdecimal() else None


class JobAppealView(EmployerRequiredMixin, JobDetailView):
    """POST: the employer appeals the removal of their job on its page (#45, D22).

    A JobDetailView, as JobApplyView: a form with errors is shown on the same page. Its
    visible_to() already gives another employer 404 for a removed job (D2). Once per
    removal (D17), never one removed by the block of their account (D21).
    """

    http_method_names = ("post",)

    def post(self, request, *args, **kwargs):
        """Save the appeal, or show the page again with the form's errors."""
        job = self.object = self.get_object()
        if not job.can_appeal():  # not removed, or appealed in another tab
            return redirect("job_detail", pk=job.pk)
        form = AppealForm(request.POST)
        if not form.is_valid():
            return self.render_to_response(self.get_context_data(appeal_form=form))
        Appeal.objects.create(
            user=request.user, job=job, text=form.cleaned_data["text"]
        )
        logger.info("Job removal appealed: job_id=%s", job.pk)
        messages.success(request, _("Appeal sent."))
        return redirect("job_detail", pk=job.pk)


class JobApplyView(WorkerRequiredMixin, JobDetailView):
    """POST: the apply form on the job page saves an application (#22, application.md R5).

    A JobDetailView, so a form with errors is shown on the same job page with everything on
    it (D1). Only POST (a GET gives 405), workers only (#19 R9).
    """

    http_method_names = ("post",)

    def post(self, request, *args, **kwargs):
        """Check that the worker may apply here, then save the form or show its errors."""
        # self.object: get_context_data() reads it when the page is shown again.
        job = self.object = self.get_object()  # 404 for a job id that does not exist
        worker = request.user
        # The page shows none of these cases a form; these checks stop a POST sent anyway.
        if not worker.can_apply():
            messages.error(request, _("Complete your profile to apply."))
            return redirect("job_detail", pk=job.pk)
        if not job.accepts_applications:
            messages.error(request, _("This job no longer takes applications."))
            return redirect("job_detail", pk=job.pk)
        if job.applications.filter(worker=worker).exists():
            messages.info(request, _("You have already applied to this job."))
            return redirect("job_detail", pk=job.pk)

        form = ApplicationForm(request.POST, job=job, worker=worker)
        if not form.is_valid():
            # The same page again, with the typed values and the errors.
            return self.render_to_response(self.get_context_data(apply_form=form))
        # The message's language (#33, application-translation.md R7, D3): Claude finds
        # it; when it cannot tell, or there is no message, the worker's site language.
        language = detect_language(form.cleaned_data["message"])
        form.instance.original_language = (
            worker.preferred_language if language is None else language
        )
        application = form.save()
        # Ids only: the message may hold a phone number or a name (#124, D9).
        logger.info(
            "Application created: application_id=%s job_id=%s worker_id=%s",
            application.pk,
            job.pk,
            worker.pk,
        )
        notify_new_application(request, application)  # the employer (#27)
        # Translated now, into the employer's language, so the employer's page reads it from
        # the cache (#33, R8, D1): the worker waits once, not the employer once per
        # application. The result is not needed here; translate() never raises.
        employer_language = job.employer.preferred_language
        if application.message and application.original_language != employer_language:
            translate(application.message, employer_language)
        messages.success(request, _("Application sent."))
        return redirect("job_detail", pk=job.pk)


class OwnApplicationMixin(EmployerRequiredMixin, SingleObjectMixin):
    """The page works on an application to one of the employer's own jobs.

    accept-reject.md R5, R19, D5. Only an application in `status` to a job in one of
    `job_statuses`; like OwnOpenJobMixin, anything else is not in the queryset, so the
    answer is 404. The views have only post(), so a GET gives 405: a link must not decide.
    """

    status = Application.Status.PENDING
    job_statuses = (Job.Status.OPEN,)

    @override
    def get_queryset(self):
        """This employer's applications in `status` to jobs in `job_statuses`."""
        return Application.objects.filter(
            job__employer=self.request.user,
            job__status__in=self.job_statuses,
            status=self.status,
        ).select_related("worker")


def back_to(application):
    """The job page, scrolled to this application (accept-reject.md R6, D8)."""
    url = reverse("job_detail", args=[application.job_id])
    return redirect(f"{url}#application-{application.pk}")


class ApplicationAcceptView(OwnApplicationMixin, View):
    """POST: accept an application, part of a crew if fewer places are left (R3, R6)."""

    @override
    def get_queryset(self):
        """Not of a worker a moderator blocked: 404, as for anything else (#45, D10)."""
        return super().get_queryset().filter(worker__blocked_at__isnull=True)

    def post(self, request, *args, **kwargs):
        """Accept, say how many workers were taken and whether the job is filled now."""
        application = self.get_object()
        try:
            application.accept()
        except ApplicationStateError:
            # Another tab or a double tap decided it a moment earlier (D6).
            messages.info(request, _("This application was already decided."))
            return back_to(application)
        count = application.workers_accepted
        messages.success(
            request,
            ngettext(
                "Accepted: %(count)d worker from %(name)s.",
                "Accepted: %(count)d workers from %(name)s.",
                count,
            )
            % {"count": count, "name": application.worker.name},
        )
        logger.info(
            "Application accepted: application_id=%s job_id=%s employer_id=%s "
            "workers=%s",
            application.pk,
            application.job_id,
            request.user.pk,
            count,
        )
        notify_decision(request, application)  # the worker (#27)
        if application.job.status == Job.Status.FILLED:
            messages.success(
                request,
                _("The job is filled. The other pending applications were closed."),
            )
            logger.info(
                "Job filled: job_id=%s employer_id=%s",
                application.job_id,
                request.user.pk,
            )
        return back_to(application)


class ApplicationRejectView(OwnApplicationMixin, View):
    """POST: reject an application (R4, R6)."""

    def post(self, request, *args, **kwargs):
        """Reject and say so."""
        application = self.get_object()
        try:
            application.reject()
        except ApplicationStateError:
            messages.info(request, _("This application was already decided."))
            return back_to(application)
        messages.success(
            request,
            _("Rejected: %(name)s.") % {"name": application.worker.name},
        )
        logger.info(
            "Application rejected: application_id=%s job_id=%s employer_id=%s",
            application.pk,
            application.job_id,
            request.user.pk,
        )
        notify_decision(request, application)  # the worker (#27)
        return back_to(application)


class ApplicationCancelView(OwnApplicationMixin, View):
    """POST: cancel an accepted worker of an open or filled job (R18-R20, D2)."""

    status = Application.Status.ACCEPTED
    job_statuses = (Job.Status.OPEN, Job.Status.FILLED)

    def post(self, request, *args, **kwargs):
        """Cancel, and say whether the job is open again."""
        application = self.get_object()
        try:
            reopened = application.cancel()
        except ApplicationStateError:
            messages.info(request, _("This application was already decided."))
            return back_to(application)
        name = application.worker.name
        if reopened:
            text = _("Cancelled: %(name)s. The job is open again.") % {"name": name}
        else:
            text = _("Cancelled: %(name)s.") % {"name": name}
        messages.success(request, text)
        logger.info(
            "Application cancelled: application_id=%s job_id=%s employer_id=%s",
            application.pk,
            application.job_id,
            request.user.pk,
        )
        if reopened:
            logger.info(
                "Job reopened: job_id=%s employer_id=%s",
                application.job_id,
                request.user.pk,
            )
        # After the change is saved and logged, as in JobCancelView (#37, job-done.md D12).
        notify_cancelled(request, application)
        return back_to(application)


class ApplicationWithdrawView(WorkerRequiredMixin, SingleObjectMixin, View):
    """POST: the worker withdraws their own application (#26, my-applications.md R18).

    Workers only; only their own applications are in the queryset, so any other id gives
    404. Only post(), so a GET gives 405: a link must not withdraw.
    """

    @override
    def get_queryset(self):
        """Only the logged-in worker's applications."""
        return self.request.user.applications.all()

    def post(self, request, *args, **kwargs):
        """Withdraw and go back to "My applications"."""
        application = self.get_object()
        try:
            reopened = application.withdraw()
        except ApplicationStateError:
            # Decided, or the job started, since the page was loaded.
            messages.info(request, _("This application can no longer be withdrawn."))
            return redirect("my_applications")
        messages.success(request, _("Application withdrawn."))
        logger.info(
            "Application withdrawn: application_id=%s job_id=%s worker_id=%s",
            application.pk,
            application.job_id,
            request.user.pk,
        )
        if reopened:
            logger.info(
                "Job reopened: job_id=%s worker_id=%s",
                application.job_id,
                request.user.pk,
            )
        return redirect("my_applications")
