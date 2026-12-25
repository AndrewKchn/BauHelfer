# UI mockups

Phone screens (390 × 844) of the finished BauHelfer as planned in M3, drawn with AI during #15
and saved here in #122. They are **frozen**: they show the plan, not the app. Where a ticket
decides differently, the spec says so, and the screen stays as it is. In M8 the defense shows
them next to screenshots of the real app: planned → built.

Screens are drawn at 390 px (iPhone 12–14); the app itself is checked at 360 px, the project's
phone width (a small Android phone, `docs/TESTING.md`).

Before writing the spec of a ticket, find its screens below and compare: every difference
(a field, a label, a layout) becomes a decision in the spec, not a fix after the merge.

Details on a screen that are in no ticket yet (for example the distance on job cards or the
"2 / 3 workers found" bar) are proposals: the ticket decides whether they become features.

Each screen is shown 180 px wide; click it to see it full size.

The **Built** row shows the real app: one screenshot per screen in `built/`, 390 px wide, light
theme, full page, test data only. A ticket that changes a screen overwrites its file, so
`git log -- docs/mockups/built/<screen>.png` shows how the screen grew (decided in #19).
`uv run pytest tests/e2e/built_screenshots.py` takes them again with made-up data.

## Worker: find a job, apply, get accepted

| Jobs list + filters | Job detail + apply | Map, near me | My applications |
| --- | --- | --- | --- |
| <img src="jobs-list.png" width="180" alt="Jobs list + filters"> | <img src="job-detail.png" width="180" alt="Job detail + apply"> | <img src="map.png" width="180" alt="Map, near me"> | <img src="my-applications.png" width="180" alt="My applications"> |
| #18 | #19, #22, #32, #64 | #41, #42 | #25, #26 |
| **Built:** <img src="built/jobs-list.png" width="180" alt="Jobs list as built"> | <img src="built/job-detail.png" width="180" alt="Job detail as built"> | <img src="built/map.png" width="180" alt="Map as built"> | <img src="built/my-applications.png" width="180" alt="My applications as built"> |

## Employer: post a job, pick workers, chat, review

| Post a job | My jobs + applications | Chat, dark mode | Worker profile + review |
| --- | --- | --- | --- |
| <img src="post-a-job.png" width="180" alt="Post a job"> | <img src="my-jobs.png" width="180" alt="My jobs + applications"> | <img src="chat.png" width="180" alt="Chat, dark mode"> | <img src="worker-profile.png" width="180" alt="Worker profile + review"> |
| #16, #17, #64 | #20, #23, #24 | #35, #36 | #38, #39 |
| **Built:** <img src="built/post-a-job.png" width="180" alt="Post a job as built"> | <img src="built/my-jobs.png" width="180" alt="My jobs as built"> <img src="built/job-applications.png" width="180" alt="Applications on the job page as built"> | <img src="built/chat.png" width="180" alt="Chat as built"> | <img src="built/worker-profile.png" width="180" alt="Worker profile as built"> |

## Decided differently

| Screen | Mockup | App | Decided in |
| --- | --- | --- | --- |
| Post a job | "From · To" | start time + hours | #15 (`docs/specs/job.md` D2) |
| Post a job | district found on the map ("Found on the map · Schwabing-West") | a search field "Postcode or place" with suggestions from the server (HTMX); the employer picks a district or a town, no geocoding | #16, #41 (`docs/specs/job-places.md` D1, D14, D17) |
| Post a job, Jobs list | a district | a location: a Munich district or a town around Munich; the label says "Location" | #41 (D9) |
| Post a job | rate "12,00" with a comma | a dot: the number field (`<input type="number">`) takes only a dot; the browser may show a comma in its own language. Kept in #97 | #16, #97 |
| Post a job | photo tiles in the form | photos are added on the job's edit page, which opens after "Publish" at `#photos`; the form says so | #64 (D10, D13, D21) |
| Post a job | an "Add" tile with a camera | a file field (several files) and an "Add photos" button | #64 (D14) |
| Jobs list | district · date · time on one line | location on its own line (cut with "…"), date and time below | #18 (D8) |
| Jobs list | "This week" | "Next 7 days" / "Next 30 days", counted from today | #18 (D12) |
| Jobs list | filters change the list at once | a "Show" button next to the location, the page reloads | #18 (D9, D11) |
| Jobs list | phone only | on laptops (from 1024 px) the filters are a column on the left | #18 (D13) |
| Jobs list | "No photo" tile | a hard-hat icon with "No photo" | #64 (D26) |
| Job detail | "1 of 3 workers found" | "Needs 3 workers" until someone is accepted, then "1 of 3 workers found" | #19, #24 (`docs/specs/accept-reject.md` D10) |
| Job detail | "Translated by AI" | built in #32: "Translated by AI" with a "Show original" toggle | #19, #32 |
| Job detail | the employer's rating | built in #39: "★ 4,7 (3 reviews)", the tag summary and a link "3 reviews →" to the employer's page | #19, #39 (`docs/specs/ratings.md` D4) |
| Job detail | "Workers I bring" with "−" / "+" | a number field | #22 (`docs/specs/application.md` D4) |
| Job detail | a big photo box | without photos a low strip instead | #19 (D11) |
| Job detail | phone only | the photo is 16 : 9 on a laptop | #19 (D11) |
| My jobs | one list | swipeable groups with status tabs | #20 (`docs/specs/my-jobs.md` D1, D2) |
| My jobs | a status badge on the card | none: the tab above says it | #20 (D13) |
| My jobs | "Demolition · Thu 22 Oct" on one line | the date on its own line under the job type | #20 (D9) |
| My jobs | the district | the photo square, the address above the location | #20 (D3) |
| My jobs | "Applications (3)" with the list in the card | "3 applications", a link to the job page; the job page shows the list to its employer instead of the employer card | #20, #23 (`docs/specs/applications-list.md` D15, D16) |
| My jobs | Accept / Reject in the card | on the job page, in the owner's list | #24 (`docs/specs/accept-reject.md`, `applications-list.md` D15) |
| My jobs | "Accept 2" | "Accept 2", or "Accept 1 of 2" when fewer places are left | #24 (D1) |
| My jobs | "Accepting 2 fills the job: you need only 1 more." | "Accepting fills the job: the other pending applications will be closed." | #24 (D9) |
| My jobs | "Workers found 2 / 3" bar in the card | the bar on the owner's job page | #24 (D11, D19) |
| My jobs | "Crew of 2 · ★ 4,7 (9) · work permit ✓" | "2 workers" in bold; no crew size, no "work permit ✓"; since #39 "★ 4,7 (9)" on the next line | #24 (D22, D23), #39 (`docs/specs/ratings.md`) |
| My jobs | no way to take back an acceptance | "Cancel" on an accepted application | #24 (D2, D26) |
| My jobs | "Mark as done" | the button on the card in the "Filled" and "Past" tabs | #24, #37 (`docs/specs/job-done.md`) |
| My jobs | — | "Rate the workers" on a done card while someone is left to rate | #38 (`docs/specs/reviews.md` D15) |
| My applications | one list with badges | tabs by status, as "My jobs"; no badge on the card, a photo instead | #26 (`docs/specs/my-applications.md` D1, D13) |
| My applications | "Open chat" | built in #35: a "Chat" button on the card | #26, #35 |
| My applications | "Done", "Rate the employer" | a "Done" tab (#37); "★ Rate the employer" in orange → `btn-primary`, "Rated ★4" after the review (#38) | #26 (D3), #37, #38 (`docs/specs/reviews.md` R10, D11) |
| My applications | green banner "… accepted your application" | none; an email instead | #26 (#27) |
| My applications | — | a "Withdraw" button and a "Past" tab | #26 (D3, D5) |
| Worker profile + review | the "Rate the work" form with a comment on the profile | a separate review page with stars and tags, no comment | #38 (`docs/specs/reviews.md` D2, D4) |
| Worker profile + review | five stars | "★ 4,7 (9 reviews)" | #39 (`docs/specs/ratings.md` D10) |
| Worker profile + review | "✓ Confirmed: allowed to work in Germany" | "✓ Allowed to work in Germany (confirmed by the worker)" | #39 (D12) |
| Worker profile + review | "new, no reviews" | "No reviews yet" | #39 (D7) |
| Worker profile + review | a review with a comment | a review with tags | #38, #39 (`reviews.md` D2) |
| Chat, dark mode | "Application accepted · Tue 20 Oct" | a date line per day | #35 (`docs/specs/chat.md` D8) |
| Chat, dark mode | a send icon | a "Send" button | #35 |
| Chat, dark mode | "translated from Ukrainian · original" in the footer | under the bubble "Translated from Ukrainian by AI · Show original", as for descriptions and applications | #36 (`docs/specs/chat-translation.md` D7) |
| Chat, dark mode | "New messages load every few seconds" | "New messages appear every few seconds." | #35 (D14) |
| Chat, dark mode | — | a "Chats" page and an unread count in the menu | #35 (D16) |
| Map, near me | price markers spread at the jobs' addresses | one round marker per place with the number of its jobs; the prices are in the popup | #42 (`docs/specs/job-map.md` D3) |
| Map, near me | a dashed circle of the radius around "me" | only the point "me"; no circle | #42 (D7) |
| Map, near me | a card of the chosen job at the bottom of the map | a popup above the marker, one line per job | #42 (D3) |
| Map, near me | "Schwabing-West · 1,2 km" | the distance to the centre of the job's place, not its address | #41, #42 (D5) |
| Map, near me | "Near me", "within 5 km" and "6 jobs" above the map | the same, plus all the other filters of the list; a radius around a place too | #42 (D2, D10) |
| Map, near me | the map right under "Near me" | on a phone the map stands under all the filters; from 1024 px the filters are a column on its left | #42 (D2) |
