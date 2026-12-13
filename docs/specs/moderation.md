# Spec: moderation in the admin panel (#45)

Status: **agreed for iteration 1**, before any tests. I decided D1 and D2 and accepted
Claude's defaults D3–D6 on 2026-12-13; after checking the pages by hand I decided D7. The decisions of iterations 2 and 3 are added before
their tests.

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

## Iterations

1. **Removing a job** (D1–D7): the status and its migration; the 404 of D2 and the notice;
   contacts and chat (D3); the tabs (D4, D7); the admin action (D6).
2. **Blocking a user**: decisions before its tests.
3. **Search and filters, reviews, one photo**: decisions before its tests.
4. **Translations** into the 7 languages.

## Known limitations

- **A removed job's text stays visible to its applicants (D2).** They saw it before; the
  notice tells them it was removed.
- **Nobody is told (D5).** Both learn it from the "Removed by a moderator" tab of their
  list (D4, D7) or the notice on the job page.
