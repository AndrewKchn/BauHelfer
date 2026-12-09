"""Test data the tests of every app share: users, jobs, the job form (#172).

Moved here from the jobs tests (test_views.py, test_application.py, test_notifications.py),
which the other apps imported them from.
"""

import datetime
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import EmployerProfile, WorkerProfile
from apps.jobs.models import Job

User = get_user_model()


NEXT_WEEK = timezone.localdate() + datetime.timedelta(days=7)


def make_employer(email, **fields):
    """An employer with a filled company profile (#12), ready to post jobs."""
    user = User.objects.create_user(
        email=email, password="x", role="employer", **fields
    )
    EmployerProfile.objects.create(
        user=user, company_name="Huber Bau GmbH", trades=["demolition"]
    )
    return user


def make_job(employer, **fields):
    """A saved open job of `employer`; `fields` replace the defaults."""
    values = {
        "job_type": "demolition",
        "description": "Tear down a garden shed.",
        "original_language": "de",
        "address": "Lindwurmstraße 1",
        "district": "sendling",
        "date": NEXT_WEEK,
        "start_time": datetime.time(8, 0),
        "hours": 6,
        "workers_needed": 2,
        "hourly_rate": Decimal("20.00"),
        **fields,
    }
    return Job.objects.create(employer=employer, **values)


def form_data(**fields):
    """What the browser sends for a correctly filled job form."""
    return {
        "job_type": "carrying",
        "description": "Carry tiles to the third floor.",
        "address": "Leopoldstraße 50",
        "district": "schwabing_west",
        "date": NEXT_WEEK.isoformat(),
        "start_time": "07:30",
        "hours": "4",
        "workers_needed": "3",
        "hourly_rate": "20.00",
        **fields,
    }


def make_worker(email="ivan@example.com", team_size=3, profile=True, permit=True):
    """A worker; by default one who can apply: profile and work-permit confirmation."""
    user = User.objects.create_user(
        email=email,
        password="x",
        role="worker",
        work_permit_confirmed_at=timezone.now() if permit else None,
    )
    if profile:
        WorkerProfile.objects.create(
            user=user,
            team_size=team_size,
            skills=["demolition"],
            languages=["de"],
            legal_status="minijob",
        )
    return user


def confirmed(user):
    """Mark `user`'s address as confirmed, as #81's link (or an admin) does (D13)."""
    user.email_verified_at = timezone.now()
    user.save()
    return user


def detail_url(job):
    """The job's page."""
    return reverse("job_detail", args=[job.pk])
