# Spec: moderation in the admin panel (#45)

Status: **agreed for iteration 1**, before any tests. I decided D1 and D2 and accepted
Claude's defaults D3–D6 on 2026-12-13; after checking the pages by hand I decided D7.
Iteration 2: I decided D8–D10 and accepted Claude's defaults D11–D15 on 2026-12-13.
Iteration 3: I decided D16, D17, D19, D20, D22, D23 and accepted Claude's defaults D18,
D21, D24–D26 on 2026-12-13. Its tests and code come in two parts: the model and the
admin, then the pages.
Iteration 4: I decided D27–D29 on 2026-12-13 and D30 on 2026-12-14.
Iteration 5: I decided D31 on 2026-12-14.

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
    **Changed by D20:** a job is removed on its own admin page, by choosing a reason; the
    action is gone.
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

### Iteration 3: appeals

D16. **A blocked user reaches the appeal through `/blocked/`, after the right password**
     (mine, 2026-12-13). The login form, having checked the password (D13), keeps the
     user's id in the session for a short time and sends them to `/blocked/`: their reason
     and the appeal form. Without that mark the page sends them to the login. The password
     is typed once, and nobody sees another user's reason. As Facebook and Google do.
     Rejected: A, a public page asking for the email and the password again (typed twice,
     a second login form to protect from guessing); C, a form with the email only (anyone
     appeals in another's name, floods the moderators, and learns which addresses are
     blocked). Revisit when users ask to appeal by email.
D17. **One appeal per block** (mine, 2026-12-13). After sending it, `/blocked/` shows "sent
     on …" and later the moderator's answer, no form. A new block (a new `blocked_at`)
     allows a new appeal. If the moderator was wrong, they unblock. The moderators' list
     holds one appeal per block; DSA Art. 20 asks for a complaint and an answer, not for
     repeats. Rejected: B, one open at a time and again after a refusal (the same user
     writes after every refusal); C, no limit (a double tap or anger fills the list).
     Revisit when users complain that a refusal was hasty.
D18. **The form has one field, "Why is this a mistake?", required, up to 2000 characters**
     (Claude's default, accepted). The user reads the answer on `/blocked/` at the next
     login; no email (D9). Revisit as D9.
D19. **The moderator decides "Accepted" or "Rejected" and writes a short answer; "Accepted"
     unblocks** (mine, 2026-12-13). One decision in one place: the appeal's admin page
     calls `unblock()` (D12) when it is accepted, so "right, but still blocked" cannot
     happen. After "Rejected" the user reads the answer on `/blocked/`; after "Accepted"
     they simply log in. The moderators' list and the header count show the appeals
     without a decision. DSA Art. 20 asks to explain the decision on a complaint.
     Rejected: B, the decision without text (the user does not learn why); C, the answer
     only, unblocking separately on the user's page (two places, easy to forget one).
     Revisit when one moderator's answer needs a second one's check.
D20. **A moderator removes a job on its admin page by choosing a reason; the action "Remove
     selected jobs" goes** (mine, 2026-12-13; changes D6). As blocking (D12): one place,
     the reason is always there, one way to learn. `JobAdmin.save_model()` sets `REMOVED`
     when a reason is chosen; admin's history records it. Clearing the reason brings the
     job back, as clearing the block's reason unblocks (D12). Many jobs at once are one
     spammer's, and blocking them removes all their jobs (D10). Rejected: B, keep the
     action and add the reason on the job page afterwards (two steps, a removal without a
     reason when the second is forgotten); C, the action with a page asking the reason
     (the most code, for what D10 already does). Revisit when moderators remove many jobs
     of users they do not block.
D21. **Job reasons: illegal work, fraud, spam, misleading, other; a job removed by a block
     reads "The employer's account was blocked"** (Claude's default, accepted). "Fake
     profile" does not fit a job, so the list is its own. Such a job is appealed through
     the block (D16), not on its own. Revisit as D9.
D22. **The employer of a removed job appeals on its page; "Accepted" brings the job back by
     itself** (mine, 2026-12-13). Under the notice of D2 the employer reads the reason and
     the same form, one appeal per removal (as D17). On "Accepted" the job becomes FILLED
     if it has all its workers, otherwise OPEN; the applications were never touched (D3),
     so they fit. A job whose day has passed comes back OPEN and still lands in "Past",
     where nobody can apply. Rejected: B, the moderator sets the status by hand after
     accepting (the "two places" of D19). Revisit when a job must come back to another
     status.
D23. **Moderators find appeals in an admin list, on the user's and the job's admin page,
     and as a count in the header** (mine, 2026-12-13, when choosing D9). The list shows
     the appeals without a decision first; the user's and the job's page list their own
     appeals (an inline); staff see "Appeals N" in the site's header while N > 0, as the
     unread chats (#35). Revisit when appeals need an email to the moderators.
D24. **One `Appeal` model for both** (Claude's default, accepted). The user, the job (empty
     for a block), the text, when it was sent, the decision (empty, accepted, rejected),
     the answer, who decided and when. "One per block" means no appeal sent after
     `blocked_at`; "one per removal" needs the time of the removal, so the job gets
     `removed_at` and `removed_reason` (D21). Revisit when an appeal needs more than one
     answer.
D25. **The session mark of D16 lasts 15 minutes** (Claude's default, accepted): enough to
     write the text, gone before the next person at a shared computer. Revisit when users
     lose their text.
D26. **Only the employer reads a removed job's reason; its workers see the notice of D2 as
     before** (Claude's default, accepted). The reason is about the employer's ad, not
     about them. Revisit when workers ask why.

### Iteration 4: search and filters, reviews, one photo

D27. **The admin's user list shows who is blocked: a "Blocked" column with the reason and
     a filter by the reason** (mine, 2026-12-13; the look is Claude's default, accepted).
     The "active" filter mixes blocked users with those who have not confirmed their
     address (#81), so a moderator could not find the blocked ones. The column reads the
     reason, empty for everyone else; the filter shows all blocked users or one reason.
     Revisit when moderators need the date of the block in the list.
D28. **The admin's job list shows the employer: a column with their email** (mine,
     2026-12-13). Before, the list showed the job, the place, the workers, the rate and
     the status, but not who posted it, so a moderator opened every job to see whose it
     was. The employer comes in the same query as the jobs. Revisit when moderators need
     the company name instead.
D29. **The admin's job list is searched by the employer's email and the address** (mine,
     2026-12-13; option A). A moderator who notices one bad job looks for the others of
     the same employer, or for other jobs at a suspicious address. Nothing on the site lets
     users report a job yet, so the moderator finds them by browsing; the "Report" idea went
     to #99. Rejected: B, also the company name and the description (the description is
     shown in 7 languages but only its original would be searched, so a word a moderator
     reads may find nothing); C, no search (all jobs of one employer only by sorting and
     scrolling). Revisit when users can report a job, or when moderators search by words of
     the description.
D30. **A moderator hides a review; the row stays and the author cannot rate again** (mine,
     2026-12-14; option B). A review has no text, only stars and tags (reviews.md R1), so
     what breaks the rules is the rating itself: a revenge or a fake one. A `removed_at`
     date hides it: `visible()` leaves it out, so it is gone from the profile, the job
     page, the ratings and the "about me" part of the data export at once. The author
     cannot write a new one, as their review still exists (reviews.md D6). The details are
     Claude's default, accepted: the review admin has a list with two actions, "Remove
     from the site" and "Bring back"; its page is read-only and there is no add or delete.
     Nobody is told (as D5): the author still sees their review in their own lists and
     export. A hidden review still counts as "the other side has rated", so it does not
     hide again the fair review the other side wrote (reviews.md R6). Rejected: A,
     deleting the row (within the 14 days `can_review` lets the author rate again); C,
     deleting it and remembering who rated (the same trace as B, with more code). Revisit
     when reviews get a text, or when the author must learn why.

### Iteration 5: translations

D31. **The moderation words join the glossary; "appeal" is "обжалование" / "оскарження"**
     (mine, 2026-12-14; option A; the other new rows are Claude's default, accepted).
     Five rows in translations.md: moderator, block, appeal, remove, reason. "Appeal"
     names the button, the form and the moderator's count; the word means contesting a
     decision. A job is "снята" / "знята", not "удалена": its row stays (D1). Rejected:
     B, "апелляция" / "апеляція" (sounds like a court to a worker on a building site);
     C, "жалоба" / "скарга" (taken by the "Report" idea of #99, so two different
     complaints would share a word). Revisit when the "Report" button is built.

## Iterations

1. **Removing a job** (D1–D7): the status and its migration; the 404 of D2 and the notice;
   contacts and chat (D3); the tabs (D4, D7); the admin action (D6).
2. **Blocking a user** (D8–D15): `blocked_at`, the reason and the note, and their
   migration; the admin page (D12, D15); the login message (D13); the #81 link and resend
   (D8); jobs, contacts, emails and the "Blocked" badge (D10).
3. **Appeals** (D16–D26): the job's reason on its admin page instead of the action (D20,
   D21); `Appeal` and `Job.removed_at` / `removed_reason`, and their migrations (D24);
   `/blocked/` with the session mark (D16, D25); the form on the removed job's page (D22,
   D26); one appeal each (D17, D18); the decision and the answer, unblocking and bringing
   the job back (D19, D22); the admin list, the inlines and the header count (D23).
4. **Search and filters, reviews, one photo**: the block in the user list (D27), the
   employer in the job list (D28) and the search in it (D29); hiding a review (D30); the
   other decisions before their tests.
5. **Translations** into the 7 languages (D31): the glossary first, then RU and UK, then DE,
   PL, RO and TR checked by back-translation.

## Known limitations

- **A removed job's text stays visible to its applicants (D2).** They saw it before; the
  notice tells them it was removed.
- **Nobody is told (D5).** Both learn it from the "Removed by a moderator" tab of their
  list (D4, D7) or the notice on the job page.
- **The answer to an appeal is read only on the site (D18).** A blocked user sees it at
  the next login on `/blocked/`, an employer on the job's page; no email tells them it came.
