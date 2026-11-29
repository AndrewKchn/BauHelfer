# One job from start to end

A walk through the whole site with real clicks, as the people who use it: employers who write
in German and workers who read other languages.

## How it works

Markus runs a small renovation firm in Munich. On Saturday he is tearing out an old kitchen in
Schwabing and needs one more pair of hands to carry the rubble down. He writes the job in
German: what, where, when, how many hours, and how much he pays per hour (never below the
German minimum wage).

Mihai came to Munich from Romania last year. His German is still weak, so he uses the site in
English. He sees Markus's job translated into English, checks the pay and the district, and
applies with a short message.

Markus gets an email, looks at Mihai's profile and accepts him. Now both see each other's
phone number and the exact address, and they can chat: Markus writes in German, Mihai reads
English, and the other way round.

When the work is over, the employer marks the job as done, and both rate each other. The
ratings appear on their profiles, so the next employer can see who is reliable.

## Try it yourself

Run the project on your computer as in README → "Run locally". No account or key is needed
anywhere: emails are printed in the terminal where `runserver` runs, and a stand-in translator
replaces Claude.

Leave the server running and open a second terminal in the project folder:

```bash
# Demo jobs, workers and reviews, so the site looks in use (asks for a password: choose any)
uv run python manage.py seed_demo
```

Open two browser windows side by side, a normal one for the employer and a private one for the
worker.

Part 1 follows Markus and Mihai from registration to the chat. Their Saturday is still ahead,
so part 2 continues with two people from the demo data whose job ended yesterday.

## Part 1: Markus and Mihai

### 1. Markus registers

1. Open http://127.0.0.1:8000, switch the language to **Deutsch** in the header.
   **Expect:** the whole page is in German, and stays German on every next page.
2. "Registrieren":

   | Field | Value |
   |---|---|
   | E-Mail | markus@bauhelfer.example |
   | Passwort | Baustelle2026! |
   | Passwort bestätigen | Baustelle2026! |

   "Registrieren". **Expect:** a page asking to confirm the address.
3. In the terminal, find the email to Markus and open its link in Markus's window.
   **Expect:** Markus is logged in and asked who he is.
4. "Ich suche Helfer", then:

   | Field | Value |
   |---|---|
   | Name | Markus Huber |
   | Telefon | +49 151 0000 0001 |
   | Firmenname | Huber Renovierung |
   | Gewerke | Abriss, Trockenbau |
   | E-Mail-Benachrichtigungen | leave ticked |

   "Profil speichern". **Expect:** Markus's profile page.

### 2. Mihai registers

1. In the other window, keep the language **English**. "Register":

   | Field | Value |
   |---|---|
   | Email | mihai@bauhelfer.example |
   | Password | Baustelle2026! |
   | Password confirmation | Baustelle2026! |

   "Register", then open the link from the terminal in Mihai's window.
2. "I am looking for work", then:

   | Field | Value |
   |---|---|
   | Name | Mihai Ionescu |
   | Phone | +49 151 0000 0002 |
   | I am allowed to work in Germany | tick |
   | Team size | 1 |
   | Skills | Demolition, Carrying materials |
   | Languages you speak | Romanian, English |
   | Legal status | Self-employed (Gewerbe) |
   | Email notifications | leave ticked |

   "Save profile". **Expect:** Mihai's profile page, no warning about the work permit.

### 3. Markus posts the job

1. Open the menu **☰** in the header, "Job einstellen". Fill in the form from top to bottom:

   | Field | Value |
   |---|---|
   | Art der Arbeit | Abriss |
   | Beschreibung | Alte Küche ausbauen und den Schutt in den Container tragen, 3. Stock ohne Aufzug. |
   | Adresse | Musterstraße 1 |
   | Stadtteil | Schwabing-West |
   | Datum | next Saturday |
   | Beginn | 08:00 |
   | Stunden | 6 |
   | benötigte Helfer | 1 |
   | Stundenlohn, € | 12 |

2. "Job veröffentlichen". **Expect:** an error under "Stundenlohn" that names the German
   minimum wage, 13,90 €.
3. Change the rate to 18, "Job veröffentlichen" again. **Expect:** the job's page.
4. On the job's page, "Bearbeiten": add a photo of the kitchen, any picture.
   **Expect:** the photo is on the job's page and as a small picture in the job list.

### 4. Mihai finds the job and applies

1. On the home page, filter by Schwabing-West. **Expect:** Markus's job is in the list.
2. Open it. **Expect:** the description is in English, with "Translated from German by AI ·
   Show original". "Show original" shows the German text without reloading the page;
   "Show translation" brings the English back. The street is not shown yet: "The exact address
   is shown after the employer accepts you."
   On your computer the stand-in translator only puts `[en]` in front of the German text;
   the live site translates with Claude.
3. Under the job:

   | Field | Value |
   |---|---|
   | Message to the employer | Hello, I have done demolition work before and can start at 8. |

   "Send application". **Expect:** "You applied"; on ☰ → "My applications" the job waits for an
   answer.

### 5. Markus accepts Mihai

1. **Expect:** an email to Markus about the new application, in German, in the terminal.
   Open its link in Markus's window. **Expect:** the job's page at Mihai's application, his
   message translated into German.
2. Open Mihai's name. **Expect:** his profile with skills and languages.
3. Back on the job, "1 annehmen". **Expect:** "Gefundene Helfer 1 / 1"; an email to Mihai
   in English says he was accepted.

### 6. Contacts and chat

1. Mihai, ☰ → "My applications". **Expect:** accepted; the exact address and Markus's phone are
   shown, and a "Chat" button.
2. Mihai, "Chat": writes "What should I bring?", "Send". **Expect:** within a few seconds the message appears
   in Markus's window, in German, and ☰ shows a badge with the unread message.
3. Markus opens the chat from ☰ → "Chats", answers "Handschuhe und Arbeitsschuhe, alles
   andere ist da.", "Senden".
   **Expect:** Mihai reads it in English.

Here part 1 ends. Markus can mark the job done only after Saturday, when the work is over:
reviews are only for work that really happened. Part 2 shows that step with a job that ended
yesterday.

## Part 2: Thomas and Andrei, the day after the work

Thomas Berger had an old garden shed taken down yesterday by Andrei Popescu and his crew of
three. Both accounts come from `seed_demo`; log in with the password you gave it. They have no
confirmed address, so this part sends no emails.

### 7. Thomas marks the job done and rates the crew

1. In Markus's window, ☰ → "Abmelden"; "Anmelden" as `thomas.berger@demo.example` with
   the `seed_demo` password. **Expect:** the site is in
   German, Thomas's language.
2. ☰ → "Meine Jobs", tab "Besetzt" (the crew filled the job): the card "Schuttbeseitigung",
   yesterday, Pasing-Obermenzing, has the button "Als erledigt markieren". Press it, confirm.
   **Expect:** the job is under "Erledigt"; the button "Helfer bewerten" appears.
3. "Helfer bewerten" opens the job's page. At Andrei's application, "Bewerten":

   | Field | Value |
   |---|---|
   | Sterne | 5 |
   | Was lief gut? (optional) | Pünktlich, Fleißig |

   "Bewertung veröffentlichen".
   **Expect:** "Bewertung veröffentlicht."; back on the job's page, Andrei's application
   says "Bewertet: ★5".

### 8. Andrei rates Thomas

1. In Mihai's window, ☰ → "Log out"; "Log in" as `andrei.popescu@demo.example` with the
   `seed_demo` password. **Expect:** the site is in
   Romanian, Andrei's language; switch it to **English** in the header.
2. ☰ → "My applications", tab "Done": the card "Debris clearing", yesterday,
   Pasing-Obermenzing, "Rate the employer":

   | Field | Value |
   |---|---|
   | Rating | 5 |
   | What went well? (optional) | Paid in full and on time, Clear instructions |

   "Publish review". **Expect:** back on the "Done" tab, the card says "Rated ★5".
3. **Expect:** now that both have rated, both reviews are visible: Andrei's profile shows one
   review more and the tags Thomas chose; Thomas's public page (his name on the job) shows
   Andrei's review.

## What else to look at on the way

- The site is built for phones: make a window as narrow as one (DevTools, 360 px). Every page
  fits without scrolling sideways, in the light and the dark theme.
- Every email is in its reader's language, and its link opens the right page.
- No English left on the German pages, no German on the English ones (except the originals).

## Test runs

| Date | Where | Result | Bugs found (issue or commit) |
|---|---|---|---|
| 2026-11-28 | localhost, empty database | Parts 1 and 2 pass, and everything under "What else to look at" | None in the site. The scenario text was fixed: second terminal for `seed_demo`, the ☰ menu, field tables, tab "Besetzt" and the card names in part 2 |
| 2026-11-29 | live site, after a backup (#46); old test data of my accounts removed in admin | Parts 1 and 2 pass: real emails in Gmail, the real Claude translation | None |
