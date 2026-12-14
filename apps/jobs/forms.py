"""Job forms: an employer posts or edits a job (#16); workers filter the job list (#18);
job photos, one in the admin and several on the edit page (#64); a worker applies (#22).
"""

import re
from datetime import timedelta
from typing import override

from django import forms
from django.core.validators import RegexValidator
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext, ngettext
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import Skill

from .models import (
    MINIMUM_WAGE,
    Application,
    Job,
    JobPhoto,
    Place,
    minimum_wage_on,
)
from .photos import prepare_photo
from .places import CENTRES, DISTRICT_CENTRES, TOWNS, distance_km, places_within

# The districts in official order: those with a district centre, read from Place.
DISTRICT_CHOICES = [
    (place.value, place.label) for place in Place if place in DISTRICT_CENTRES
]
OUTSIDE = Place.OUTSIDE_MUNICH
# Not "Munich area (outside the city)" in the job form: next to "Around Munich" it reads like
# the towns' group. The job card keeps that label (#41, job-places.md D11).
OUTSIDE_IN_FORM = _("Another place outside the city")
# In the job list filter it means every job outside the city, towns included (#41, D12).
OUTSIDE_IN_FILTER = _("Outside the city")

# "Near me" (#42, job-map.md R3): two numbers with at most 2 decimals, as the button sends
# them ("48.15,11.46"); a minus is allowed, so a point anywhere on the earth is valid.
NEAR_PATTERN = r"^-?\d{1,3}(\.\d{1,2})?,-?\d{1,3}(\.\d{1,2})?$"
# The radii of "within", in km (D4), and the one "Near me" uses without a valid choice.
# The empty value is "Only this place" (#42, R19, D12).
RADII_KM = ["3", "5", "10", "20"]
DEFAULT_KM = "5"


def grouped_places(outside_label):
    """The places in two groups and "outside" last, for a drop-down (#41 R8, #42 R18).

    The job form and the job list filter show the same groups; only the label of "outside"
    differs: another place in the form, everything outside in the filter (#42, D11, D16).
    """
    return [
        (_("Munich"), DISTRICT_CHOICES),
        (
            _("Around Munich"),
            [(place.value, place.label) for place in Place if place in TOWNS],
        ),
        (OUTSIDE.value, outside_label),
    ]


class JobForm(forms.ModelForm):
    """Post or edit a job. Owner and status are not in the form: the view and model set them.

    Besides the model validators it checks that the date is not in the past and that the
    hourly rate is at least the minimum wage of the job's date (docs/specs/job-form.md R7).
    """

    class Meta:
        model = Job
        # The order of the UI mockup "Post a job". No original_language: the view takes the
        # employer's language, translation (#32) corrects it (spec D8).
        fields = (
            "job_type",
            "description",
            "address",
            "place",
            "date",
            "start_time",
            "hours",
            "workers_needed",
            "hourly_rate",
        )
        # RUF012 is wrong here: Django only reads these dicts when it builds the form class.
        labels = {"hourly_rate": _("Hourly rate, €")}  # noqa: RUF012
        help_texts = {  # noqa: RUF012
            # The only free text of a job: everything else is a key or a number, shown in
            # the reader's language anyway.
            "description": _(
                "Write in your language, up to 1000 characters. Workers read it in theirs."
            ),
        }
        widgets = {  # noqa: RUF012
            # The class is set here, because daisyUI styles the <textarea> itself.
            "description": forms.Textarea(
                attrs={"rows": 4, "class": "textarea w-full"}
            ),
            # type="date" / "time" make phones show a date or time picker. The browser sends
            # and expects ISO values (2026-11-03, 08:00), whatever the page language.
            "date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "start_time": forms.TimeInput(format="%H:%M", attrs={"type": "time"}),
        }

    def __init__(self, *args, **kwargs):
        """Give the browser the same limits as the server (idea from #15).

        Set after the fields are built: Django would otherwise put its own min="0" on the
        number fields. "Today" is read here, on every request, not once at server start.
        """
        super().__init__(*args, **kwargs)
        self.fields["date"].widget.attrs["min"] = timezone.localdate().isoformat()
        for name in ("hours", "workers_needed"):
            self.fields[name].widget.attrs.update(min=1, max=10)
        self.fields["hourly_rate"].widget.attrs["min"] = MINIMUM_WAGE
        # 70 places in one list are hard to scan: two <optgroup> headings (#41, R8, D11).
        # The first choice stays Django's empty "---------".
        self.fields["place"].choices = [
            self.fields["place"].choices[0],
            *grouped_places(OUTSIDE_IN_FORM),
        ]

    @property
    def place_label(self):
        """The name the search field shows for the chosen place (R17), empty if none."""
        value = self["place"].value()
        if value == OUTSIDE:
            return OUTSIDE_IN_FORM
        return Place(value).label if value in Place.values else ""

    def clean_date(self):
        """A job cannot be posted for a day that is over (Munich time)."""
        day = self.cleaned_data["date"]
        if day < timezone.localdate():
            raise forms.ValidationError(_("The date cannot be in the past."))
        return day

    @override
    def clean(self):
        """The hourly rate must reach the minimum wage of the job's own date (#95, #17)."""
        cleaned_data = super().clean()
        day = cleaned_data.get("date")
        rate = cleaned_data.get("hourly_rate")
        # Missing when that field has its own error already; then there is nothing to compare.
        if day is not None and rate is not None:
            wage = minimum_wage_on(day)
            if rate < wage:
                self.add_error(
                    "hourly_rate",
                    _("At least %(wage)s € on this date (German minimum wage).")
                    % {"wage": wage},
                )
        return cleaned_data


class JobFilterForm(forms.Form):
    """The filters above the job list: date, job type, location (#18, docs/specs/job-list.md).

    The one place where the filters live (spec D10): the view, and later the map (#42), only
    call filter(). Read from the address (?place=sendling), so it saves nothing; an empty
    value means "all".
    """

    date = forms.ChoiceField(
        choices=[
            ("", _("Any day")),
            ("7", _("Next 7 days")),
            ("30", _("Next 30 days")),
        ],
        required=False,
        label=_("Date"),
    )
    job_type = forms.ChoiceField(
        choices=[
            ("", _("All types")),
        ]
        + Skill.choices,
        required=False,
        label=_("Job type"),
    )
    # Every place in the job form's groups (#42, R18, D11), so the search field can write a
    # town into it. "Outside the city" keeps its meaning: every town and outside (#41, D12).
    place = forms.ChoiceField(
        choices=[
            ("", _("All locations")),
            *grouped_places(OUTSIDE_IN_FILTER),
        ],
        required=False,
        label=_("Location"),
    )
    # "Near me" (#42, job-map.md R3, D1): the worker's point, "48.15,11.46", filled by the
    # button's script, rounded to 2 decimals (about 1 km) before it leaves the phone. The
    # pattern checks the form; clean_near() checks the ranges.
    near = forms.CharField(
        required=False,
        widget=forms.HiddenInput,
        validators=[RegexValidator(NEAR_PATTERN)],
    )
    # "within" (D4). The labels ("5 km") are set in __init__, in the reader's language.
    km = forms.ChoiceField(required=False, label=_("within"))

    def __init__(self, data=None, *args, **kwargs):
        """Read the filters from `data` (the query string), with a valid radius filled in.

        With a point for "Near me" a missing or invalid radius is 5 km (R5); without one it
        is "Only this place" (R19). Filled in, not only assumed, so the drop-down shows
        what applies.
        """
        if data is not None and data.get("km") not in ["", *RADII_KM]:
            data = data.copy()  # request.GET cannot be changed, a copy can
            data["km"] = ""
        if data is not None and not data.get("km") and self._has_point(data):
            data = data.copy()
            data["km"] = DEFAULT_KM
        super().__init__(data, *args, **kwargs)
        # gettext, not gettext_lazy with %: that would fill in the label once, in the
        # language of the first request.
        self.fields["km"].choices = [
            ("", gettext("Only this place")),
            *[(value, gettext("%(km)s km") % {"km": value}) for value in RADII_KM],
        ]

    @staticmethod
    def _has_point(data):
        """True if `data` has a "Near me" point in the right form (the ranges come later)."""
        return re.fullmatch(NEAR_PATTERN, data.get("near") or "") is not None

    def clean_near(self):
        """The point as (latitude, longitude), or None if empty or not on the earth.

        The message is never shown: an invalid value is ignored (job-list.md R16).
        """
        near = self.cleaned_data["near"]
        if not near:
            return None
        latitude, longitude = (float(number) for number in near.split(","))
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise forms.ValidationError("Not a point on the earth.")
        return latitude, longitude

    @property
    def radius(self):
        """The centre and km of the radius that filters the jobs, or None (R4, R20).

        The centre is the worker's point when "Near me" is on, otherwise the chosen place's
        centre when a radius is chosen: one centre, "Near me" wins (D13). "Outside the
        city" has no centre, so no radius (D14).
        """
        self.is_valid()
        near = self.cleaned_data.get("near")
        km = self.cleaned_data.get("km")
        if near is not None:
            return near, int(km)  # never empty: __init__ fills in 5 with a point
        place = self.cleaned_data.get("place")
        if km and place in CENTRES:
            return CENTRES[place], int(km)
        return None

    @property
    def place_label(self):
        """The name the search field shows for the chosen place (#42, R24), empty if none."""
        self.is_valid()
        place = self.cleaned_data.get("place")
        if place == OUTSIDE:
            return OUTSIDE_IN_FILTER
        return Place(place).label if place else ""

    def distance_of(self, place):
        """The km from the centre of the radius to `place`'s centre, or None (R6, R22).

        None without a radius, for "outside the city", which has no centre, and for the
        chosen place itself: "Sendling · 0.0 km" under "Sendling" says nothing (#42, R22).
        """
        radius = self.radius
        if radius is None or place not in CENTRES:
            return None
        chosen = self.cleaned_data.get("place")
        if self.cleaned_data.get("near") is None and place == chosen:
            return None
        return distance_km(radius[0], CENTRES[place])

    def filter(self, queryset):
        """The jobs of `queryset` that match the chosen filters, in the same order."""
        # Not "if self.is_valid()": with ?place=moon the form is invalid, but
        # cleaned_data still holds the fields that are valid, and those must still apply.
        # The value that is not in a list is simply missing there (spec R16).
        self.is_valid()
        date_filter = self.cleaned_data.get("date")
        job_type_filter = self.cleaned_data.get("job_type")
        place_filter = self.cleaned_data.get("place")

        # So a date here is "7" or "30", never another value (#21: the old else was dead).
        if date_filter:
            # "Next 7 days" is today and the 6 days after it (spec R14, D12).
            today = timezone.localdate()
            end_date = today + timedelta(days=int(date_filter) - 1)
            queryset = queryset.filter(date__range=(today, end_date))

        if job_type_filter:
            queryset = queryset.filter(job_type=job_type_filter)

        # A radius (#42, R4, R20) replaces the place filter: the places within it, the
        # chosen one included, as one place__in in the same query, so the pages and the
        # count stay right. Jobs "outside the city" drop out: that place has no centre (D6).
        radius = self.radius
        if radius is not None:
            queryset = queryset.filter(place__in=places_within(*radius))
        elif place_filter == OUTSIDE:
            queryset = queryset.filter(place__in=[*TOWNS, OUTSIDE])
        elif place_filter:
            queryset = queryset.filter(place=place_filter)

        return queryset

    @property
    def has_filters(self):
        """True if at least one valid filter is chosen; "Reset filters" is shown then."""
        self.is_valid()
        return any(
            [
                self.cleaned_data.get("date"),
                self.cleaned_data.get("job_type"),
                self.cleaned_data.get("place"),
                self.cleaned_data.get("near"),
            ]
        )


class JobPhotoForm(forms.ModelForm):
    """One photo; the uploaded file is checked and prepared by prepare_photo() (#64, D3).

    Used by the admin's photo inline now; the job form (iteration 2) prepares its photos with
    the same function.
    """

    class Meta:
        model = JobPhoto
        fields = ("image",)  # the job comes from the page (inline) or the view

    def clean_image(self):
        """Replace the upload by the resized JPEG without EXIF, or show why it is refused.

        A stored photo is left as it is: the admin page cleans every row, and preparing it
        again would give it a new name, so deleting it would miss its file (#45).
        """
        if "image" not in self.changed_data:
            return self.cleaned_data["image"]
        return prepare_photo(self.cleaned_data["image"])


class MultipleFileInput(forms.FileInput):
    """A file input that lets the browser pick several files (the multiple attribute)."""

    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    """A file field that cleans a list of files (recipe from the Django docs, #64 D12).

    Django has no field for several files: a FileField cleans one. This one cleans each file
    of the list the same way and returns the list.
    """

    def __init__(self, *args, **kwargs):
        """Use the multiple-file input unless the caller gives another widget."""
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    @override
    def clean(self, data, initial=None):
        """Clean every file; no file at all gives the "required" error of a single field."""
        clean_one = super().clean  # FileField's check of a single file
        if isinstance(data, list | tuple) and data:
            return [clean_one(file, initial) for file in data]
        # Nothing chosen comes as []: the single-file check turns it into "required".
        return [clean_one(data, initial)]


class JobPhotosForm(forms.Form):
    """Add several photos to one job on its edit page (docs/specs/job-photos.md R16).

    All or nothing (D17): one bad file or one photo too many makes the whole form invalid,
    and save() stores none of them.
    """

    photos = MultipleFileField(
        label=_("Photos"),
        widget=MultipleFileInput(
            attrs={
                # The browser's file picker shows only these; the server still checks.
                "accept": "image/jpeg,image/png,image/webp",
                "class": "file-input w-full",
            }
        ),
        error_messages={"required": _("Choose at least one photo.")},
    )

    def __init__(self, *args, job, **kwargs):
        """The job the photos are for: its photo count limits how many more fit."""
        super().__init__(*args, **kwargs)
        self.job = job

    def clean_photos(self):
        """Check the count, then prepare every file; the first problem stops the batch."""
        files = self.cleaned_data["photos"]
        free = Job.MAX_PHOTOS - self.job.photos.count()
        if len(files) > free:
            raise forms.ValidationError(
                ngettext(
                    "You can add %(count)d more photo.",
                    "You can add %(count)d more photos.",
                    free,
                )
                % {"count": free}
            )
        prepared = []
        for file in files:
            try:
                prepared.append(prepare_photo(file))
            except forms.ValidationError as error:
                # Several files in one go: say which one is wrong.
                raise forms.ValidationError(
                    _("%(name)s: %(error)s")
                    % {"name": file.name, "error": error.messages[0]}
                ) from None
        return prepared

    def save(self):
        """Store the prepared photos for the job; returns the new JobPhoto rows."""
        # One transaction: if one row fails, no row of the batch stays (D17).
        with transaction.atomic():
            return [
                JobPhoto.objects.create(job=self.job, image=photo)
                for photo in self.cleaned_data["photos"]
            ]


class ApplicationForm(forms.ModelForm):
    """A worker applies to a job: a message and how many people they bring (#22).

    docs/specs/application.md R3, R4, D3, D4. Job and worker are not form fields: the view
    passes them in, and they go straight into the application.
    """

    class Meta:
        model = Application
        fields = ("message", "workers_offered")
        labels = {"message": _("Message to the employer")}  # noqa: RUF012
        # A box for a few lines; maxlength="500" comes from the model field by itself (D3).
        widgets = {  # noqa: RUF012
            "message": forms.Textarea(attrs={"class": "textarea w-full", "rows": 3})
        }

    def __init__(self, *args, job, worker, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.job = job
        self.instance.worker = worker
        # No more people than the crew has, and no more than the places still free (D4;
        # accept-reject.md R15).
        limit = min(worker.worker_profile.team_size, job.places_left)
        if limit == 1:
            # Nothing to choose: no field, the model's default 1 is saved.
            del self.fields["workers_offered"]
        else:
            # A new field with this worker's limit: Django checks it on the server and puts
            # min="1" max="<limit>" on the <input>, so the browser checks it too.
            self.fields["workers_offered"] = forms.IntegerField(
                label=_("Workers I bring"), min_value=1, max_value=limit, initial=limit
            )
