"""The appeals count for the header of every page (#45, docs/specs/moderation.md D23).

A context processor, as apps/chat/context_processors.py: Django calls it for every template
rendered with a request. Listed in TEMPLATES in config/settings/base.py.
"""

from .models import Appeal


def open_appeals(request):
    """`open_appeals`: the appeals without a decision for staff, 0 for anyone else.

    Anyone who is not staff gets 0 without asking the database, and so does a request
    without `user` (a foreign Host stops it before the login middleware; #132, D3).
    """
    user = getattr(request, "user", None)
    if user is not None and user.is_staff:
        return {"open_appeals": Appeal.objects.filter(decision="").count()}
    return {"open_appeals": 0}
