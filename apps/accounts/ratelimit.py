"""Counters that slow down password guessing and email flooding (#91).

docs/specs/rate-limits.md. A count lives in Django's default cache, LocMemCache: the memory
of our one gunicorn process (D1). The first try starts the period; when it ends, the cache
drops the count by itself (D10). Nothing is stored in the database.
"""

import datetime
import hashlib

from django.core.cache import cache


class RateLimit:
    """At most `limit` counted tries per key in `period`, e.g. 5 failed logins per email."""

    def __init__(self, name, limit, period):
        self.name = name
        self.limit = limit
        self.period = period

    def cache_key(self, key):
        """The cache key for `key`: hashed, so an email is never a key (R1)."""
        digest = hashlib.sha256(key.encode()).hexdigest()
        return f"ratelimit:{self.name}:{digest}"

    def is_exceeded(self, key):
        """True when `key` has used up its tries; an empty key never has (R1, D3)."""
        if not key:
            return False
        return cache.get(self.cache_key(key), 0) >= self.limit

    def hit(self, key):
        """Count one try; True only for the try that reaches the limit (R1, R7)."""
        if not key:
            return False
        cache_key = self.cache_key(key)
        # add() only sets a key that is not there yet, so only the first try starts the
        # period; incr() keeps the time it ends (D10).
        cache.add(cache_key, 0, timeout=self.period.total_seconds())
        try:
            count = cache.incr(cache_key)
        except ValueError:  # the period ended between add() and incr()
            cache.set(cache_key, 1, timeout=self.period.total_seconds())
            count = 1
        return count == self.limit

    def reset(self, key):
        """Start the count of `key` from zero (R6)."""
        if key:
            cache.delete(self.cache_key(key))


# The numbers of docs/specs/rate-limits.md R2 (D2, D8).
LOGIN_BY_EMAIL = RateLimit("login-email", 5, datetime.timedelta(minutes=15))
LOGIN_BY_IP = RateLimit("login-ip", 30, datetime.timedelta(minutes=15))
# Password reset and "Send the link again" share them: both send to one inbox.
EMAIL_BY_ADDRESS = RateLimit("email-address", 5, datetime.timedelta(minutes=15))
EMAIL_BY_IP = RateLimit("email-ip", 30, datetime.timedelta(minutes=15))


def client_ip(request):
    """The visitor's IP: the leftmost address of X-Forwarded-For, or "" without it (R4).

    REMOTE_ADDR is Render's proxy, the same for every visitor, so it is never used (D3).
    """
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return forwarded.split(",")[0].strip()


def email_key(email):
    """One counter for an address in any capitals and with spaces around it (R3)."""
    return (email or "").strip().lower()


def allow_email_request(request, email):
    """Count one email request; False, counting nothing, when a limit is used up (R8)."""
    address, ip = email_key(email), client_ip(request)
    if EMAIL_BY_ADDRESS.is_exceeded(address) or EMAIL_BY_IP.is_exceeded(ip):
        return False
    EMAIL_BY_ADDRESS.hit(address)
    EMAIL_BY_IP.hit(ip)
    return True
