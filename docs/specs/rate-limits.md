# Spec: rate limits for login, password reset and chat (#91)

Status: **agreed** for both iterations. I decided D1–D4 and D9 on 2026-12-25 (my criteria:
keep it simple with Django built-ins, and never lock everyone out because of a mistake in our
code: people must be able to use the site). D5–D8, D10 and D11 are Claude's defaults, which I
accepted on 2026-12-25, before any tests.

Marks: **(mine, date)** — my decision; **(Claude's default, accepted)** — Claude's default
that I accepted.

## Goal

Nothing stops someone from trying thousands of passwords for one account, from sending a
password reset email to one inbox again and again, or, with an accepted application, from
sending chat messages with a script. Every chat message asks Claude to detect its language
outside the daily translation limit (`job-translation.md` D11), so a script could use up the
$3 monthly spend limit and turn translation off for everyone until the month ends.

This ticket adds small counters in Django's cache: too many tries in a short time are refused
for a while, with a clear message.

Two iterations in one branch and one PR:

1. Login, password reset and "Send the link again" (#81).
2. Chat messages.

No screen of this ticket is in `docs/mockups/`: only error texts on existing forms.

### Out of scope

- Signup: it sends one email per new address, and the address must be confirmed (#81).
- A warning before the block, such as "2 attempts left" (D4).
- A CAPTCHA, or locking an account until an admin unlocks it.

## Iteration 1: login and password reset

### Requirements

R1. `apps/accounts/ratelimit.py`: a `RateLimit` with a name, a maximum and a period, and three
    operations: `is_exceeded(key)`, `hit(key)` (count one more) and `reset(key)`. The count
    lives in Django's default cache (D1) under `ratelimit:<name>:<sha256 of key>`; the first
    hit starts the period, and when it ends the count is gone (D10). An empty key (no IP, D3) is never exceeded and never counted.
R2. Limits (D2): login by email: 5 failures; login by IP: 30 failures; password reset and
    "Send the link again" by email: 5 requests; by IP: 30 requests. Every period is
    15 minutes. All six numbers are constants at the top of `ratelimit.py`.
R3. The email is the key in lower case with spaces stripped, so `Oleg@X.de ` and `oleg@x.de`
    share a counter. An unknown email is counted the same way as a registered one.
R4. The visitor's IP is the leftmost address of `X-Forwarded-For` (D3); without the header
    the key is empty, so the IP limit is skipped (tests and `runserver` have no proxy).
R5. Login (`LoginForm.clean`): before the password is checked, if the email or the IP limit
    is exceeded, the form fails with "Too many failed login attempts. Please try again in
    15 minutes or reset your password." The same text for an unknown email, a registered one
    and the IP limit, so it never tells whether an account exists. The password is not
    checked at all, even a right one (D5).
R6. A failed login (wrong email or password, unconfirmed or blocked account) counts one for
    the email and one for the IP. A successful login resets the email counter only (D6).
R7. The moment a limit is reached (the hit that makes it exceeded), the logger `accounts`
    writes one WARNING (D7): `Login blocked: user_id=<id>`, or `Login blocked: unknown
    account` for an address without an account (as the `Failed login` lines of #124), or
    `Login blocked by IP` without the IP. Refused tries while the block lasts write nothing.
R8. Password reset (`ConfirmedPasswordResetForm`) and "Send the link again"
    (`ResendVerificationForm`): every valid submit counts one for the email and one for the
    IP (D8). When a limit is exceeded, the form fails with "Too many requests. Please try
    again in 15 minutes." and sends nothing. The same for every address, as R5.
R9. Production runs exactly one gunicorn worker: `--workers=1` in `GUNICORN_CMD_ARGS` of
    `render.yaml`, checked by a test (D1).

## Iteration 2: chat messages

### Requirements

R10. Sending a chat message (`ChatView.post`) counts one per user in two limits (D9): 10 a
     minute and 100 a day. "A day" is R1's period of 24 hours from the first counted
     message, not the calendar day. The key is the user id.
R11. When either limit is exceeded, the message is not saved and Claude is not called; the
     form shows "You are sending messages too fast. Please wait a little and try again." for
     the minute limit, or "You have sent 100 messages today. Please continue tomorrow." for
     the day limit. The text stays in the field.
R12. Reaching a chat limit writes one WARNING: `Chat limit reached: user_id=<id>
     limit=<minute|day>`.

## Decisions

D1. **The counter lives in LocMemCache, Django's default cache in the server's memory** (mine,
    2026-12-25, option A; criterion: Django built-ins first, simple). No settings and no table.
    A deploy or restart sets the counters to zero, which gives an attacker 5 more tries a few
    times a week. With more than one gunicorn worker each would keep its own counters, so
    `render.yaml` sets `--workers=1` and a test checks it. A DatabaseCache table (survives
    deploys, needs `createcachetable`) and our own model (most code) were rejected.
    Revisit when: production runs more than one worker or one instance.
D2. **5 failures per email, 30 per IP, for 15 minutes** (mine, 2026-12-25, option A). The email
    limit protects one account: at most 20 guesses an hour. The IP limit is softer because
    many workers share one IP (mobile networks, a dormitory Wi-Fi) and must not lock each
    other out; it catches one address trying many accounts. Revisit when: users report being
    locked out without guessing.
D3. **The IP is the leftmost address of `X-Forwarded-For`; without the header no IP limit**
    (mine, 2026-12-25, option A). Render's docs do not say whether its proxy overwrites a
    header the visitor sent or appends to it. The leftmost address is right if Render
    overwrites; if it appends, a script can fake it and skip the IP limit, but the email limit
    still holds. The rightmost address was rejected: behind two proxies it is the same for
    every visitor, and 30 failures would lock the whole site. A manual check after the deploy
    decides which case it is (PR "How to test"). Revisit when: the manual check shows the
    header can be faked (then take the address at a fixed position from the right).
D4. **Only a message about the block, no warning before it** (mine, 2026-12-25, option A).
    "Forgot your password?" is already under the form, and the block message names it. "2
    attempts left" would need plural strings in 7 languages for a rare case. Revisit when:
    people often hit the block in real use.
D5. **While blocked, even the right password is refused** (Claude's default, accepted).
    Otherwise the guessing just goes on and the block means nothing.
D6. **A successful login resets the email counter, not the IP counter** (Claude's default,
    accepted). Otherwise an attacker logs into their own account after every 29 failures and
    the IP counter starts again.
D7. **One WARNING when a block starts, not one per refused try** (Claude's default, accepted).
    A script would otherwise fill Render's logs. User id only, never the email or the IP
    (#124).
D8. **Password reset and "Send the link again" count requests, with the same numbers**
    (Claude's default, accepted). A reset request cannot fail, so every request counts. 5
    emails per address in 15 minutes protect the inbox; #81's 10-minute pause per account
    stays as well.
D9. **Chat: at most 10 messages a minute and 100 a day per user** (mine, 2026-12-25; Claude
    recommended 20 and 200, I chose lower). The minute limit stops a script at once; the day
    limit caps the language detections one user can cause, so the $3 a month cannot be used
    up. Revisit when: real conversations reach 100 messages a day.
D10. **A fixed period from the first counted try** (Claude's default, accepted; Claude first
     drafted a sliding period and changed it before I accepted). The count ends 15 minutes (a
     minute, a day) after the first try, so a block lasts at most 15 minutes. A sliding period,
     where every try sets the time again, would never let a worker who writes every day leave
     the 100-a-day count. Refused tries are not counted.
D11. **Every test starts with an empty cache** (Claude's default, accepted): an autouse
     fixture in `tests/conftest.py` calls `cache.clear()`, so one test's counter never leaks
     into the next.

## Known limitations (→ docs/SECURITY.md)

- Anyone who knows an address can keep its owner from logging in, with 5 wrong passwords
  every 15 minutes. Password reset still works (its own counter), and the block ends by
  itself.
- A deploy or restart sets all counters to zero (D1).
- The IP limit can be skipped (D3): Render keeps an `X-Forwarded-For` header sent by the
  visitor and appends the real address after it, so a script with a new fake address on every
  try is never blocked by it. Checked on the live site on 2026-12-25 (31 tries, never
  blocked); the email limit still holds. Fix: #198.
- The chat day limit is per user: a hundred accounts with accepted applications could still
  send more, but each needs an employer to accept them first.
