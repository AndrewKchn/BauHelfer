# Spec: moderation in the admin panel (#45)

Status: **agreed for iteration 1**, before any tests. I decided D1 and D2 and accepted
Claude's defaults D3–D6 on 2026-12-13; after checking the pages by hand I decided D7.
Iteration 2: I decided D8–D10 and accepted Claude's defaults D11–D15 on 2026-12-13. The
decisions of iteration 3 are added before their tests.

## Goal

A moderator works in Django's admin (`/admin/`): finds users and jobs, removes a job that
breaks the rules, blocks a user, and removes a single job photo. A removed job disappears
from the site, but its traces stay for a dispute.

## Decisions

### Iteration 1: removing a job

D1. **A removed job gets a new status, `REMOVED`; the row stays** (mine, 2026-12-13;
    option B; criterion: traces stay for a dispute). `Job.Status.REMOVED` next to open,
    filled, done and cancelled. The job list and the map show only open jobs
    (`Job.objects.open()`), so a removed job leaves them with no new code. Applying,
    accepting, rejecting, withdrawing, cancelling, editing and "Mark as done" already work
    only on open or filled jobs, so a removed job is frozen. Rejected: A, deleting the row
    (the applications, chats and reviews go with it by `CASCADE`, nothing is left to look
    into, and it cannot be undone; deleting stays possible in the admin for a real need);
    C, `removed_at` and a reason shown to the employer (more fields, a form and strings to
    translate; a reason written by the moderator is in one language). Revisit when
    employers ask why their job was removed.
D2. **The page of a removed job is shown only to its employer and to the workers who
    applied to it, with a "Removed by a moderator" notice; everyone else gets 404** (mine,
    2026-12-13; option B; criterion as D1: both sides keep their traces). A guest or
    another worker who opens a shared link learns nothing, as for a job that does not
    exist. Rejected: A, only the employer (the workers' links in "My applications" would
    lead to 404 and their history would be lost); C, everyone with a notice (the content
    stays visible through a shared link, so the job is not hidden). Revisit when a
    removed job's text must be hidden from its applicants too (e.g. it is illegal to show).
D3. **Removing changes only the job's status; the rules read it** (Claude's default,
    accepted). The applications are not changed. While the job is removed, an accepted
    worker and the employer no longer see each other's contacts (`shows_contacts`), and
    the chat can be read but not written (`chat_writable` follows the contacts). Setting the
    status back in the admin brings everything back, so a mistake is undone in one step;
    choosing `REMOVED` in the admin's status drop-down works the same as the action of D6.
    Revisit when a removal must also end the applications for good.
D4. **"My jobs" gets a tab "Removed by a moderator"; on "My applications" every application
    of a removed job is in "Cancelled"** (Claude's default, accepted). The employer's tab
    follows the order of `Job.Status`, in `badge-warning` (red is already "Cancelled"). For
    the worker it is the same as a cancelled job (my-applications.md D9): nobody will answer
    it. Revisit when workers ask to tell a removed job from a cancelled one.
    **Changed by D7:** the worker gets a "Removed by a moderator" tab too.
D5. **No emails when a job is removed** (Claude's default, accepted). The notice of D2 and
    the tab of D4 explain it on the site. Revisit when someone complains that they did not
    understand where a job went.
D6. **An admin action "Remove selected jobs"** (Claude's default, accepted). On the job
    list in the admin: tick jobs, pick the action, they become `REMOVED`; the filter by
    status is already there. Admin's history (LogEntry) records the change, so it shows who
    removed a job and when. Revisit when moderators need to see removals without the admin.
D7. **"My applications" gets the same yellow tab "Removed by a moderator"; every application
    of a removed job is in it** (mine, 2026-12-13, after checking the pages by hand; option
    B; criterion: both sides see the same word, and "Cancelled" does not tell "the employer
    cancelled" from "a moderator removed"). It follows "Cancelled", in `badge-warning`, and
    takes its label from `Job.Status.REMOVED`, so there is no new string to translate. The
    card keeps its line "A moderator removed this job.", as the other tabs keep theirs.
    Rejected: A, keeping "Cancelled" (D4); C, "Cancelled" with a yellow badge on the card
    (the worker's card has no badge; the tab would still say "Cancelled"). Revisit when a
    removed job must look like a cancelled one to the worker (e.g. to keep a dispute quiet).

### Iteration 2: blocking a user

Today `is_active = False` already stops a user: Django's `ModelBackend` refuses the login,
and `AuthenticationMiddleware` loads the user again on every request through
`backend.get_user()`, which returns `None` for an inactive one, so a user who is logged in is
out at the next click. But `is_active = False` also means "email not confirmed yet" (#81):
the confirmation link sets it back to `True`, so an unconfirmed account that a moderator
blocks unblocks itself with its old link.

D8. **A blocked user has `blocked_at` (a date); blocking also sets `is_active = False`**
    (mine, 2026-12-13; option B; criterion: one field, one meaning). The admin list filters by
    it, and it shows when. The confirmation link and "Send the link again" (#81) refuse a
    blocked account, so blocking holds for an unconfirmed one too. Unticking "Active" alone
    is not blocking: it means what it meant before. Rejected: A, `is_active` alone (the hole
    above; blocked and unconfirmed users look the same); C, `is_active` with blocking only
    for confirmed accounts (the meaning lives in a pair of fields). Revisit when a block
    must end by itself after a time.
D9. **The reason comes from a fixed list and is shown to the user; a free note is for
    moderators only** (mine, 2026-12-13, after comparing how Facebook, Google, Reddit and
    Kleinanzeigen do it; option C with an appeal form in iteration 3). A list can be
    translated once, like the skills, so the user reads the reason in their language; a
    text the moderator writes could not be (as D1 C). The EU Digital Services Act asks
    platforms for a statement of reasons (Art. 17) and a way to complain (Art. 20); this
    student project is not bound by it, but follows the same shape. Rejected: A, nothing
    (the user only sees "Wrong email or password." and the password reset stays silent: a
    dead end); B, the reason and an email address (the site has no public address, #43 is in
    Stretch); D, a form that emails the moderators (needs a moderators' mailbox, leaves no
    traces in the admin). Revisit when moderators need a reason the list does not have.
D10. **Blocking stops the user's effect on the site, and keeps the traces** (mine,
     2026-12-13; option B). Their open and filled jobs become `REMOVED` (iteration 1); the
     contacts between them and anyone are hidden (`shows_contacts`); they get no emails;
     an employer sees "Blocked" on their applications and cannot accept them. Applications,
     chats and reviews stay. Unblocking gives back the login, the contacts and the emails,
     not the jobs: the moderator sets a job's status back by hand (as D3). Rejected: A, only
     the login (a fraud's jobs stay listed and his phone in use; workers apply into the
     void); C, unblocking brings the jobs back (it must remember which jobs the block
     removed; unblocking is rare). Revisit when moderators unblock often.
D11. **The reasons: fraud, illegal work, harassment, spam, fake profile, other** (Claude's
     default, accepted). "Illegal work" is the case of #45's example ("cash only, no
     papers"). Revisit as D9.
D12. **A moderator blocks on the user's admin page by choosing a reason; clearing it
     unblocks** (Claude's default, accepted). `UserAdmin.save_model()` sets `blocked_at` and
     `is_active = False` when a reason is chosen, and clears both when it is emptied; the
     note is a text field next to it. No admin action: an action cannot ask for the reason
     without a page of its own. Admin's history records the change. Revisit when moderators
     block many users at once.
D13. **At login, with the right password, a blocked user reads "Your account was blocked by
     a moderator. Reason: …"** (Claude's default, accepted). The same way as the hint for
     an unconfirmed address (#81, email-verification.md D2): only with the right password, so
     the form still does not show which addresses are registered. Iteration 3 adds the
     link to the appeal. Revisit with iteration 3.
D14. **Only `shows_contacts` and the emails read `blocked_at`; the job list does not**
     (Claude's default, accepted). The jobs are already removed by D10, so the list needs no
     second rule. Revisit when blocking must not remove jobs.
D15. **A moderator cannot block themselves** (Claude's default, accepted). The admin form
     refuses a reason on one's own account, so nobody locks the last moderator out by
     mistake. Revisit when there are several moderators.

## Iterations

1. **Removing a job** (D1–D7): the status and its migration; the 404 of D2 and the notice;
   contacts and chat (D3); the tabs (D4, D7); the admin action (D6).
2. **Blocking a user** (D8–D15): `blocked_at`, the reason and the note, and their
   migration; the admin page (D12, D15); the login message (D13); the #81 link and resend
   (D8); jobs, contacts, emails and the "Blocked" badge (D10).
3. **Appeals**: the page with the form, `Appeal` (for an account or a removed job), its
   admin list and inline, the count in the header for moderators; decisions before its
   tests.
4. **Search and filters, reviews, one photo**: decisions before its tests.
5. **Translations** into the 7 languages.

## Known limitations

- **A removed job's text stays visible to its applicants (D2).** They saw it before; the
  notice tells them it was removed.
- **Nobody is told (D5).** Both learn it from the "Removed by a moderator" tab of their
  list (D4, D7) or the notice on the job page.
