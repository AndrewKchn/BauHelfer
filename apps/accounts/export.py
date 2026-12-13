"""The personal-data export: everything a user sees about their own activity (#44).

docs/specs/account-deletion.md D2, D3, D9. `export_data(user)` builds a plain dict that the
export view writes as JSON. The rule of D2: the file holds nothing the user cannot already
see on their own pages, so other people appear only as the site shows them (a name, a
company, "Crew of 3"), and a review the site still hides is left out.
"""

from django.utils import timezone

from apps.reviews.models import Review


def export_data(user):
    """Everything we keep about `user` and show them, as a dict of JSON-ready values."""
    return {
        "exported_at": timezone.now().isoformat(),
        "account": _account(user),
        "worker_profile": _worker_profile(user),
        "employer_profile": _employer_profile(user),
        "jobs": [_job(job) for job in user.jobs.order_by("date", "pk")],
        "applications": [
            _application_of_worker(application)
            for application in user.applications.select_related(
                "job__employer__employer_profile"
            ).order_by("created_at", "pk")
        ],
        "reviews_written": [
            _review_written(review, user)
            for review in user.reviews_written.select_related(
                "application__job__employer__employer_profile",
                "application__worker",
            ).order_by("created_at", "pk")
        ],
        "reviews_about_me": [
            _review_about_me(review)
            for review in Review.objects.visible()
            .about(user)
            .select_related(
                "author__worker_profile", "author__employer_profile", "application__job"
            )
            .order_by("created_at", "pk")
        ],
    }


def name_of_employer(employer):
    """The employer as the site names them: the company, or the person without one."""
    profile = getattr(employer, "employer_profile", None)
    return profile.display_name() if profile else employer.name


def _when(value):
    """A date, time or datetime as an ISO string; None stays None (D9)."""
    return value.isoformat() if value is not None else None


def _account(user):
    """The account itself; never the password hash, which the user cannot use."""
    return {
        "email": user.email,
        "name": user.name,
        "phone": user.phone,
        "role": user.role,
        "preferred_language": user.preferred_language,
        "email_notifications": user.email_notifications,
        "date_joined": _when(user.date_joined),
        "email_verified_at": _when(user.email_verified_at),
        "work_permit_confirmed_at": _when(user.work_permit_confirmed_at),
    }


def _worker_profile(user):
    """The worker profile, or None for a user without one (D11)."""
    profile = getattr(user, "worker_profile", None)
    if profile is None:
        return None
    return {
        "team_size": profile.team_size,
        "skills": profile.skills,
        "languages": profile.languages,
        "legal_status": profile.legal_status,
    }


def _employer_profile(user):
    """The employer profile, or None for a user without one (D11)."""
    profile = getattr(user, "employer_profile", None)
    if profile is None:
        return None
    return {"company_name": profile.company_name, "trades": profile.trades}


def _chat(application):
    """The whole chat of `application`, both sides, oldest first (D2)."""
    return [
        {
            "from": message.sender.name,
            "text": message.text,
            "sent_at": _when(message.created_at),
        }
        for message in application.messages.select_related("sender")
    ]


def _job(job):
    """One of an employer's jobs, with its photos as links (D3) and its applications."""
    return {
        "job_type": job.job_type,
        "description": job.description,
        "address": job.address,
        "place": job.place,
        "date": _when(job.date),
        "start_time": _when(job.start_time),
        "hours": job.hours,
        "workers_needed": job.workers_needed,
        "hourly_rate": str(job.hourly_rate),
        "status": job.status,
        "created_at": _when(job.created_at),
        "photos": [photo.image.url for photo in job.photos.order_by("pk")],
        "applications": [
            {
                "worker": application.worker.name,
                "message": application.message,
                "workers_offered": application.workers_offered,
                "workers_accepted": application.workers_accepted,
                "status": application.status,
                "created_at": _when(application.created_at),
                "chat": _chat(application),
            }
            for application in job.applications.select_related("worker").order_by(
                "created_at", "pk"
            )
        ],
    }


def _application_of_worker(application):
    """One of a worker's applications, with its job and chat, as "My applications" shows."""
    job = application.job
    return {
        "job": {
            "job_type": job.job_type,
            "date": _when(job.date),
            "start_time": _when(job.start_time),
            "place": job.place,
            "employer": name_of_employer(job.employer),
        },
        "message": application.message,
        "workers_offered": application.workers_offered,
        "workers_accepted": application.workers_accepted,
        "status": application.status,
        "created_at": _when(application.created_at),
        "chat": _chat(application),
    }


def _review_written(review, user):
    """A review `user` wrote; "about" names the other side as the site does."""
    application = review.application
    if application.worker_id == user.pk:
        about = name_of_employer(application.job.employer)
    else:
        about = application.worker.name
    return {
        "about": about,
        "job_date": _when(application.job.date),
        "rating": review.rating,
        "tags": review.tags,
        "created_at": _when(review.created_at),
    }


def _review_about_me(review):
    """A visible review about the user, signed as in the review list (ratings.md D3)."""
    return {
        "by": str(review.author_label),
        "job_date": _when(review.application.job.date),
        "rating": review.rating,
        "tags": review.tags,
        "created_at": _when(review.created_at),
    }
