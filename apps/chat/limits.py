"""At most 10 chat messages a minute and 100 a day per user (#91).

docs/specs/rate-limits.md R10-R12, D9. Every message asks Claude for its language, outside
the daily translation limit: without these, a script in one chat could use up the monthly
spend limit and turn translation off for everyone. The counters are those of login
(apps/accounts/ratelimit.py): in the cache, a fixed period from the first message (D10).
"""

import datetime
import logging

from django.utils.translation import gettext as _

from apps.accounts.ratelimit import RateLimit

# "apps.chat.limits". The user id only (#124).
logger = logging.getLogger(__name__)

PER_MINUTE = RateLimit("chat-minute", 10, datetime.timedelta(minutes=1))
PER_DAY = RateLimit("chat-day", 100, datetime.timedelta(days=1))


def message_limit_error(user):
    """None, counting the message, when `user` may send one; else the reason (R11).

    A refused message is not counted (D10). The day's reason comes first: waiting a minute
    would not help.
    """
    key = str(user.pk)
    if PER_DAY.is_exceeded(key):
        return _("You have sent 100 messages today. Please continue tomorrow.")
    if PER_MINUTE.is_exceeded(key):
        return _(
            "You are sending messages too fast. Please wait a little and try again."
        )
    for limit, name in ((PER_MINUTE, "minute"), (PER_DAY, "day")):
        if limit.hit(key):
            logger.warning("Chat limit reached: user_id=%s limit=%s", user.pk, name)
    return None
