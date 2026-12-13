# Spec: account deletion and data export (#44)

Status: **agreed**, before any tests. I decided D1, D2, D4, D6 and accepted Claude's
defaults D3, D5, D7–D11 on 2026-12-13.

## Goal

A user downloads everything we keep about them as one JSON file, and deletes their account
after a confirmation step. Deleting removes their personal data and the files of their job
photos (GDPR Art. 15, 17 and 20).

## Decisions

D1. **Deleting the account deletes everything linked to it, by `CASCADE`; nothing is
    anonymised** (mine, 2026-12-13; option A). `user.delete()` already removes the profile,
    the jobs with their photos and files, the applications, chat messages, reviews and
    cached translations (SECURITY.md). It is the least code and the least data kept (GDPR
    data minimisation, #11). Rejected: B, keeping the account as "Deleted user" with its
    email and phone erased (every place that shows a name changes; the texts of messages can
    still hold a name or a phone number); C, keeping the reviews of others without an author
    (a review hangs on its application, which goes by `CASCADE`, so the model would change).
    Revisit when a list of reviews is public (#39) or a user complains about a lost chat or
    rating.
D2. **The export holds everything the user sees about their own activity on the site, no
    more** (mine, 2026-12-13; option B). Their account and profile, their jobs, their
    applications, every chat they take part in with the other person's messages and name, the
    applications to their jobs (an employer), the reviews they wrote and the reviews about
    them. One rule: the file shows nothing the user cannot already see on their pages, so
    the export opens no new data (GDPR Art. 15 and 20). Rejected: A, only what the user wrote
    (a chat without the answers cannot be read; reviews about the user are their data too);
    C, the other person's name replaced by "the other person" (a phone number in a message
    text stays; an employer cannot use an application without its name). Revisit when the
    site shows a user something about others that should not leave it.
D3. **Job photos are links in the JSON, not files** (Claude's default, accepted). The bucket
    is public and its URLs do not expire (job-photos.md D30), so a link opens the photo for
    as long as the job exists; files would need a ZIP. Revisit when a user asks for the
    photos themselves.
D4. **Deleting asks for the user's password** (mine, 2026-12-13; option A). Only the
    password stops someone else on an unlocked phone; Django checks it with
    `user.check_password()`. A user who forgot it resets it first (#9). Rejected: B, typing
    one's email (it stands on the page, anyone holding the phone types it); C, a button
    only (two clicks and the account is gone). Revisit when users sign in without a
    password.
D5. **The confirmation page lists what goes and links to the export first** (Claude's
    default, accepted). It names what is deleted, including what the other side loses (D1),
    and offers "Download my data" above the password field, because nothing can be
    downloaded afterwards. Revisit when users ask to restore a deleted account.
D6. **No deletion while an accepted job is still ahead; the page says why and links to each
    one** (mine, 2026-12-13; option B; criterion: the people it touches get an email,
    notifications.md D13). "Ahead" = an accepted application whose job is open or
    filled and not over (`Job.is_over`); a job marked done is behind, even on its day. Instead of the password field the page says "First cancel these jobs"
    (an employer) or "First withdraw from these jobs" (a worker) and lists them, date and
    place, each a link: an employer to the job's page with its "Cancel" button
    (`job_detail`), a worker to "My applications" with "Withdraw" (`my_applications`).
    Cancelling there emails the workers as before (#37); nothing new is sent. A job that has
    started cannot be withdrawn from, so it blocks until its day is over. Rejected: A,
    deleting silently (the other side learns it on site); C, cancelling everything inside
    the deletion (more code, and a worker's withdrawal still emails nobody). Revisit when
    users complain that they cannot leave at once.
D7. **The links stand at the bottom of the user's own profile page** (Claude's default,
    accepted). A block "My data" on the worker's and the employer's profile page with "Download
    my data" and "Delete account" (red, `btn-error`). The profile is where a user looks for
    their own data. Revisit when the site gets a settings page.
D8. **`/accounts/export/` and `/accounts/delete/`, for logged-in users only** (Claude's
    default, accepted). A guest is sent to the login page (`LoginRequiredMixin`), like the
    other pages of one's own. Revisit when an admin needs to export for a user.
D9. **The file is `bauhelfer-data-<date>.json`, indented, keys in English** (Claude's
    default, accepted). It opens readably in any text editor; the keys are the code's names,
    not translated, so the file is the same in every language. Values from a fixed list
    (skills, statuses) are their codes (`demolition`, `accepted`). Revisit when a user cannot
    read it.
D10. **After deleting, the user is logged out and lands on the home page with "Your account
     has been deleted."** (Claude's default, accepted). Django's `logout()` ends the session;
     the message uses the messages framework, like the other confirmations. Revisit when
     users ask for a confirmation email.
D11. **A user without a role has no profile page, so no links; the URLs still work for
     them** (Claude's default, accepted). Such a user has no jobs, applications or chats,
     only the account. Revisit when users without a role ask how to leave.

## Iterations

1. **Export** (D2, D3, D7–D9): a function that builds the dict, unit-tested by D2; a view
   that sends it as a file; the links on the profile pages.
2. **Deletion** (D1, D4–D6, D10, D11): the password form; the block of D6 with its links;
   delete, log out and redirect; the confirmation page with the export link (D5). The photo
   files are already deleted with the account (`test_deleting_employer_deletes_files`); one
   integration test checks it through the page.
3. **Translations** into the 7 languages.

## Known limitations

- **The other side loses data too (D1).** When worker Ivan deletes his account, employer
  Maria loses her chat with him (her own messages included), the review he gave her (her
  rating changes or disappears) and the review she gave him. When an employer deletes their
  account, every worker who had an application to one of their jobs loses that application,
  its chat and both reviews.
- **Other people's data leaves in the file (D2).** The export holds the other person's name
  and messages from the user's chats and, for an employer, the workers' applications, which
  may hold a phone number. The user can already see and screenshot all of it on the site.
- **Photo links stop working with the job (D3).** A photo link in an old export opens nothing
  once its job or the account is deleted.
- **A worker's withdrawal emails nobody (D6).** The employer sees the free place on their
  page, as with any withdrawal (notifications.md D6). Pending applications and open jobs
  without an accepted worker do not block: they go silently with the account (D1).
- **A user without a role sees no links (D11).** They reach the pages only by typing the URL.
