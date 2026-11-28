# One job from start to end

A walk through the whole site with real clicks, as two people use it: an employer who writes
in German and a worker who reads English.

## How it works

Thomas runs a small renovation firm in Munich. On Saturday he is tearing out an old kitchen in
Schwabing and needs one more pair of hands to carry the rubble down. He writes the job in
German: what, where, when, how many hours, and how much he pays per hour (never below the
German minimum wage).

Mihai came to Munich from Romania last year. His German is still weak, so he uses the site in
English. He sees Thomas's job translated into English, checks the pay and the district, and
applies with a short message.

Thomas gets an email, looks at Mihai's profile and accepts him. Now both see each other's
phone number and the exact address, and they can chat: Thomas writes in German, Mihai reads
English, and the other way round.

After Saturday Thomas marks the job as done. Both rate each other, and the ratings appear on
their profiles, so the next employer can see that Mihai is reliable.

## Try it yourself

Run the project on your computer as in README → "Run locally". No account or key is needed
anywhere: emails are printed in the terminal where `runserver` runs, and a stand-in translator
replaces Claude.

To see the site as it looks in use, with other jobs, workers and reviews around yours, fill it
with demo data first. The command asks for a password for the demo accounts; choose any.

```bash
uv run python manage.py seed_demo
```

Open two browser windows side by side, a normal one for Thomas and a private one for Mihai.
Make one of them as narrow as a phone (DevTools, 360 px): the site is built for phones.

### 1. Thomas registers

1. Open http://127.0.0.1:8000, switch the language to **Deutsch** in the header.
   **Expect:** the whole page is in German, and stays German on every next page.
2. "Registrieren": enter `thomas@bauhelfer.example` and a password.
   **Expect:** a page asking to confirm the address.
3. In the terminal, find the email to Thomas and open its link in Thomas's window.
   **Expect:** Thomas is logged in and asked who he is.
4. "Ich suche Helfer". Fill in the name (Thomas Huber), the phone, the company name and the
   trades; save. **Expect:** Thomas's profile page.

### 2. Mihai registers

1. In the other window, keep the language **English**. "Register" as
   `mihai@bauhelfer.example`, confirm the address with the link from the terminal.
2. "I am looking for work". Fill in the name (Mihai Popescu), the phone, skills (Demolition,
   Carrying materials), languages (Romanian, English), legal status, tick "I am allowed to
   work in Germany"; save. **Expect:** Mihai's profile page, no warning about the work permit.

### 3. Thomas posts the job

1. "Job einstellen": Demolition, a description in German (e.g. "Alte Küche ausbauen und den
   Schutt in den Container tragen, 3. Stock ohne Aufzug."), an address, Schwabing-West, next
   Saturday, 8:00, 6 hours, 1 worker.
2. Enter 12 € per hour first. **Expect:** an error that names the minimum wage, 13,90 €.
3. Change it to 18 €, save. **Expect:** the job's page.
4. "Bearbeiten": add a photo of the kitchen, any picture.
   **Expect:** the photo is on the job's page and as a small picture in the job list.

### 4. Mihai finds the job and applies

1. On the home page, filter by Schwabing-West. **Expect:** Thomas's job is in the list.
2. Open it. **Expect:** the description is in English, with "Translated from German by AI ·
   Show original". "Show original" shows the German text without reloading the page;
   "Show translation" brings the English back. The street is not shown yet: "The exact address
   is shown after the employer accepts you."
   On your computer the stand-in translator only puts `[en]` in front of the German text;
   the live site translates with Claude.
3. Write "Hello, I have done demolition work before and can start at 8." and "Send
   application". **Expect:** "You applied"; on "My applications" the job waits for an answer.

### 5. Thomas accepts Mihai

1. **Expect:** an email to Thomas about the new application, in German, in the terminal.
   Open its link in Thomas's window. **Expect:** the job's page at Mihai's application, his
   message translated into German.
2. Open Mihai's name. **Expect:** his profile with skills and languages.
3. Back on the job, "1 annehmen". **Expect:** "Gefundene Helfer 1 / 1"; an email to Mihai
   in English says he was accepted.

### 6. Contacts and chat

1. Mihai, "My applications". **Expect:** accepted; the exact address and Thomas's phone are
   shown, and a "Chat" button.
2. Mihai writes "What should I bring?". **Expect:** within a few seconds the message appears
   in Thomas's window, in German, and "Chats" in his menu shows it as unread.
3. Thomas answers "Handschuhe und Arbeitsschuhe, alles andere ist da.".
   **Expect:** Mihai reads it in English.

### 7. After Saturday: done and reviews

1. The site lets Thomas mark the job done only when the work is over, so the reviews are only
   for work that really happened. To try it now: open http://127.0.0.1:8000/admin/ with the
   account from README → "Run locally", Jobs → this job, set the date to yesterday, save.
2. Thomas, "Meine Jobs": "Als erledigt markieren", confirm.
   **Expect:** the job is under "Erledigt"; an email to Mihai asks him to rate Thomas.
3. Thomas, "Helfer bewerten": 5 stars and what went well, "Bewertung veröffentlichen".
4. Mihai opens the link from his email, rates Thomas, publishes.
5. **Expect:** Mihai's profile shows the rating and the tags Thomas chose; Thomas's public
   page shows Mihai's review; "My applications" says "Rated ★5"; the chat is closed for new
   messages but can still be read.

## What else to look at on the way

- Every page fits a phone (360 px) without scrolling sideways, in the light and the dark theme.
- Every email is in its reader's language, and its link opens the right page.
- No English left on Thomas's pages, no German on Mihai's (except the originals).

## Test runs

| Date | Where | Result | Bugs found (issue or commit) |
|---|---|---|---|
| | localhost | | |
| | live site | | |
