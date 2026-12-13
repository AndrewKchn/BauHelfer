"""What stands in the way of deleting an account (#44, account-deletion.md D6).

Deleting removes everything by CASCADE (D1), so an accepted job still ahead would vanish
without a word to the other side. Such jobs block the deletion: the user cancels or
withdraws first, through the pages that already email the people it touches.
"""

from apps.jobs.models import Application, Job


def jobs_in_the_way(user):
    """`user`'s accepted jobs still ahead, soonest first (D6).

    A job is in the way when it has an accepted application of `user` (a worker) or to
    one of `user`'s jobs (an employer), is open or filled (a job marked done is behind),
    and its day is not over (Job.is_over, Munich time).
    """
    is_their_job = (
        {"applications__worker": user}
        if user.role == user.Role.WORKER
        else {"employer": user}
    )
    candidates = (
        Job.objects.filter(
            status__in=(Job.Status.OPEN, Job.Status.FILLED),
            applications__status=Application.Status.ACCEPTED,
            **is_their_job,
        )
        .distinct()  # one row per job, even with several accepted workers
        .order_by("date", "start_time", "pk")
    )
    # is_over is Python (a night shift ends the next day); a user has a few such jobs.
    return [job for job in candidates if not job.is_over]
