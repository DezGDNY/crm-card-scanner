# Card scan → Twenty

A phone-friendly page that turns a business card into a contact in [Twenty CRM](https://twenty.com).
Take a photo of the card (front, and back if it has one), Claude reads it, you check the details,
and the person (and their company) is saved to Twenty. No card? Skip the photos and type the
details in instead.

Three optional tools go with it: **follow-ups** in your calendar, **keep in touch** (who you haven't
contacted in a while), and a weekly **duplicate list**. Use only the ones you want.

It runs entirely inside [n8n](https://n8n.io), as workflows built from n8n's own nodes:
no extra server, no app to install. Save the page to your phone's home screen and it behaves
like an app.

| Scan | Scan (dark) | Check | Saved |
|---|---|---|---|
| ![Scan screen, light theme](docs/screenshots/1-scan-light.png) | ![Scan screen, dark theme](docs/screenshots/2-scan-dark.png) | ![Check the details screen](docs/screenshots/3-check.png) | ![Saved to Twenty screen](docs/screenshots/4-saved.png) |

| Introduced by, cards given | Keep in touch | Duplicates |
|---|---|---|
| ![Saved page with the introducer and the card given](docs/screenshots/7-introduced-by.png) | ![Keep in touch page](docs/screenshots/5-keep-in-touch.png) | ![Possible duplicates page](docs/screenshots/6-duplicates.png) |

*Screenshots use made-up test data.*

## What it does

1. **Scan.** Front and back photo slots (on Android, tapping a slot offers the camera) or a link
   from their QR code (see below), "Where did you meet?", optional tags, and whether to keep the
   card photos in Twenty.
2. **Read.** Both photos go to Claude in one request; it returns only what is printed on the card
   (it is told never to guess). A photo that isn't a card, or a file that isn't an image, is
   flagged and you type the details instead.
3. **Check.** Everything is pre-filled and editable. If Twenty already has the person (same email,
   or same first + last name) you choose to **update** them (empty fields are filled; nothing is
   overwritten) or create a new person. A matching company is linked rather than duplicated.
   After you press Save it looks again with what you typed, so a typed email that's already in
   Twenty updates that person, and a company with the same name or website is linked, rather than
   Twenty refusing a duplicate.
4. **Save.** Creates or updates the Person, creates or links the Company (new companies get this
   person as main contact), adds a "Met at …" note, and attaches the card photos if you chose to.
5. **Saved.** A summary of exactly what changed, with **Open in Twenty** and **Scan another card**.

**Optional follow-ups.** The Check page can also take a *Next step* and a *Follow up* date (Tomorrow,
In 3 days, In 1 week, In 2 weeks, or pick a date). Saving then also:

- creates a **Twenty task** ("Follow up with <name>: <next step>"), due at 9:00 that day, assigned to
  you and linked to the person and company;
- adds an **all-day Google Calendar event** for that day: marked free, **no guests** (so the contact is
  never emailed), with the next step, where you met and links back to the task and person in Twenty.

**QR codes.** Many people now offer a QR code instead of a card. Scan it with your phone's camera,
copy the link and paste it into *Or a link from their QR code*:

- a QR that holds the contact itself (vCard / MeCard) is read exactly, no AI;
- a **LinkedIn** link is saved on the person (LinkedIn shares no details with other apps, so you type
  the name);
- a digital business card page is fetched: if it offers a contact file ("Save contact"), that file is
  read exactly; otherwise Claude reads the page text, with the same "never guess" rule as photos.

Because the link comes from a stranger, the workflow only fetches public web addresses: no IP
addresses, internal or single-word host names, unusual ports or `user@` addresses, every redirect is
checked the same way, and slow or very large pages are cut off.

**Optional phone contacts.** *Add to my phone contacts?* (Yes / No, No by default) also saves the person to your
**Google Contacts** (name, work, emails, phones, links, address, where you met, and a link to them in
Twenty), so it appears in your phone's Contacts app. It is skipped when any of the card's emails or
phone numbers is already in your contacts (phones are compared by their last 10 digits, so formatting
doesn't matter). A Google problem never stops the Twenty save; the Saved page says what happened.

**Optional: who introduced you, and which card you gave.** The Check page can also ask *Introduced by* (a list
of everyone in Twenty, saved as a link between the two people) and *Gave them my card* (for people with
more than one business card). Someone already saved as the introducer is never replaced, and cards given
add up over time.

Two small companion workflows keep follow-ups going:

- **Calendar sync** (every 5 minutes): edit a task in Twenty and its event follows; delete the task and
  the event is deleted; mark it Done and the event stays (a record of when you last spoke). Tasks you
  create directly in Twenty with a due date get an event too. Calendar changes never touch Twenty.
- **Morning push** (8:30): if any tasks are due or overdue, one [ntfy](https://ntfy.sh) notification
  with the **count only**, so no names pass through the public relay. Tapping it opens your tasks.

### Keep in touch (optional)

The morning push can also look for people you haven't contacted in a while (60 days unless you change
it). "Contact" means a note on the person or a finished task about them; emails and meetings are not
counted.

- Each morning it makes a **"Keep in touch: <name>"** task for the longest-quiet people, never more than
  a set number open at once (3 unless you change it), so they can't pile up.
- **Done** takes the person off the list until they go quiet again. **Deleting** the task means "not
  now": they can come back after a week.
- The whole list is on a page at `/webhook/keep-in-touch`. You can link to it from Twenty's side menu,
  or show it inside a Twenty dashboard.

### Weekly duplicate list (optional)

Every Monday at 8:45 it looks for people and companies that seem to be in Twenty twice: same email, same
phone with a shared name, same name at the same company, same website. If it finds any, you get one push
with the count; the list is at `/webhook/contact-duplicates`. It changes nothing: you merge them in Twenty.

### Themes

Light and dark themes: the page follows the phone's setting; the Light / Dark switch reloads the
page with `?theme=light` or `?theme=dark`. n8n pages can't store anything, so to keep a theme, save
that URL as your home-screen shortcut.

## Requirements

- **n8n**, self-hosted (tested on 3.7.6; earlier versions of the card scan ran on 2.49.8). The official Docker image includes the
  image library the *Edit Image* node needs.
- **Twenty** with API access (tested on v2.68.1).
- For phone contacts (optional): a **Google account** whose contacts sync to your phone.
- For follow-ups (optional): a **Google Calendar** you can sign in to from n8n, and the
  [ntfy](https://ntfy.sh) app on your phone.
- An **Anthropic API key**. The workflow uses `claude-opus-5-5`; change `model` in the config if you
  prefer. Cost is roughly one US cent per card, about two with front and back.

## Setup

1. **Twenty API key.** In Twenty: Settings → Developers → API → **Create API key**, and pick a role
   for it. A role that can read and write People, Companies, Notes and Attachments is enough.
2. **n8n credentials.** Create two *Header Auth* credentials in n8n:
   - `Twenty card-scan`: name `Authorization`, value `Bearer <your Twenty key>`
   - `Anthropic card-scan`: name `x-api-key`, value `<your Anthropic key>`

   Open each one and note its id, the last part of the address bar (`…/home/credentials/<id>`);
   it goes in the config. The keys stay in n8n's credential store; nothing in this repo holds a key.
3. **Attachment field id** (only needed for keeping card photos). Twenty uploads files against the
   `file` field of the `attachment` object. List objects with the Metadata API
   (`GET /rest/metadata/objects`, see [Twenty's API docs](https://docs.twenty.com/developers/extend/api)),
   find the object whose `nameSingular` is `attachment`, and copy the `id` of its field named
   `file`. You can also browse the Metadata schema under Settings → Developers → API.
4. **Optional custom fields.** Standard Twenty People don't have tags, a website, an address or a
   source field. Each is optional in the config (`null` = not used):
   - `tags`: a **Multi-select** field on People. Its option values (Settings → Data Model → the field
     → ⋮ → *Show API values*) must match the `value`s in the config; `label`s are what the page shows.
   - `website` (a **Links** field) and `address` (an **Address** field): when these are `null`, the
     website and address are written into the note instead, so nothing is lost.
   - `metThrough`: a **Relation** field on People that points to People, where each person has *one*
     introducer. API name `metThrough`. In the config:
     `"metThrough": { "field": "metThrough", "label": "Introduced by" }`
   - `cardsGiven`: a **Multi-select** field on People, one option per business card you hand out:
     `"cardsGiven": { "field": "cardsGiven", "label": "Gave them my card", "options": [{ "label": "Design studio", "value": "STUDIO" }] }`
   - `source` / `addedBy`: **Text** fields stamped with a fixed value on new people.
5. **Configure and build.**
   ```sh
   cp config.example.json config.json   # then edit config.json
   python build_card_scan.py            # writes card-scan.workflow.json
   ```
   | Key | What it is |
   |---|---|
   | `formUrl` | The public URL of the form: your n8n address + `/form/card-scan` |
   | `twentyApiUrl` | How **n8n** reaches Twenty (e.g. an internal Docker address) |
   | `twentyUiUrl` | Where **your browser** opens Twenty (used by "Open in Twenty") |
   | `credentials` | The two n8n credentials' ids and names, from step 2 |
   | `attachmentFileFieldId` | From step 3 |
   | `saveSuccessfulRuns` | `false` keeps card photos and contact details out of n8n's run history |
   | `personFields` | Step 4 |
   | `companyPrimaryContact` | `null` for a standard Twenty. If you added a Relation field from Company to one Person, its API name |

   `config.json` is git-ignored. Python 3.9+ with no extra packages.
6. **Import.** In n8n: *Import from file* → `card-scan.workflow.json`. Open the *Claude reads card*
   node and one Twenty node (e.g. *Find people*) to confirm they show your credentials, then
   activate the workflow.
7. **Open it on your phone** at `formUrl`, and add it to your home screen.

### Follow-ups (optional)

Leave `followUp` out of `config.json` and the Check page has no follow-up fields. To turn them on:

1. **Twenty.** Give your key's role read + add/edit on **Tasks** and **Task targets** too. Add a
   **Text** field to the Task object with the API name **`calendarEventId`** (label e.g.
   "Calendar event ID"); the workflows use it to find each task's event. Find your workspace
   member id (Settings → Members, or `GET /rest/workspaceMembers`) for `assigneeMemberId`.
2. **Google.** In a Google Cloud project, enable the Google Calendar API and create an OAuth client
   (Web application) with the redirect URL n8n shows on its credential page
   (`https://<your n8n>/rest/oauth2-credential/callback`). Set the consent screen to *In production*,
   or Google ends the sign-in every 7 days. In n8n create a **Google Calendar OAuth2 API** credential
   with that client, sign in, and note its id.
3. **Calendar alert.** Events use your calendar's default all-day notification (Google's API can't
   put a same-day time on an all-day event), so set Google Calendar → Settings → your calendar →
   *All-day event notifications* to e.g. *On the day at 9:00 AM*.
4. **Configure, build, import.**
   ```sh
   python build_card_scan.py       # adds the follow-up steps
   python build_followup_jobs.py   # writes followup-calendar-sync / followup-morning-push .workflow.json
   ```
   | `followUp` key | What it is |
   |---|---|
   | `assigneeMemberId` | Your Twenty workspace member id |
   | `calendarId` | `primary` = the main calendar of the Google account you signed in with |
   | `timezone` | For due dates and the 8:30 push, e.g. `America/New_York` |
   | `eventsForTasksSince` | Tasks made in Twenty before this time never get events (so turning this on doesn't flood your calendar with old tasks); set it to now |
   | `ntfyTopicUrl` | Your ntfy topic; pick a long random name, as anyone who knows it can read it |
   | `googleCalendar` | The Google credential's id and name, from step 2 |

   Import and activate both job workflows as well.
5. **Phone contacts (optional, works without follow-ups).** In the same Google Cloud project enable
   the **Google People API**. In n8n create a **Google Contacts OAuth2 API** credential with the same
   OAuth client, sign in with the account your phone syncs, and add to `config.json`:
   ```json
   "googleContacts": { "defaultYes": false, "credential": { "id": "…", "name": "Google Contacts card-scan" } }
   ```
   `defaultYes: true` pre-selects *Yes*. Rebuild and re-import `card-scan.workflow.json`. Leave
   `googleContacts` out and the question isn't shown.
6. **Optional failure alerts.** Set `errorWorkflowId` to an n8n *error workflow* of your own (one that
   starts with an *Error Trigger*) and every workflow here runs it when it fails. n8n only accepts an
   error workflow that is active.

### Keep in touch, duplicates (optional)

Both read the `followUp` section of `config.json`, so set up *Follow-ups* above first. (The duplicate list
uses only its `timezone` and `ntfyTopicUrl`.) Your Twenty key's role needs to read People, Companies, Note
targets, Tasks and Task targets, and to add Tasks and Task targets.

- **Keep in touch.** Part of the morning push. Fill in `keepInTouch`, run `python build_followup_jobs.py`
  again and import `followup-morning-push.workflow.json` in place of the old one:

  | `keepInTouch` key | What it is |
  |---|---|
  | `quietDays` | Days without contact before someone is suggested |
  | `perDay` | The most keep-in-touch tasks open at once |
  | `everyDays` | Days before someone comes back after you delete their task |
  | `leaveOut` | Ids of people never to suggest, e.g. yourself (the id is in the address of their Twenty page) |

  Set `keepInTouch` to `null` and the push only counts your follow-ups, as before.
- **Duplicate list.** `python build_contact_duplicates.py`, import `contact-duplicates.workflow.json` and
  activate it. Two records that really are different? Add their ids to `NOT_DUPLICATES` at the top of the
  script and rebuild.
- **A push service with a login** (such as your own ntfy server): create a *Header Auth* credential for it in
  n8n and put its id and name in `credentials.ntfy`. Leave that `null` for a public ntfy.sh topic.

Already using an earlier version? Your `config.json` keeps working: every new feature stays off until you add
its setting.

## Security and privacy

- **Keep the pages private.** They have no login: anyone who can reach the form pages can add to your CRM,
  spend your API credit and, with *Introduced by* on, see your contacts' names. The keep-in-touch
  and duplicates pages list contacts to anyone who opens them. Put n8n on a private network (a VPN such as Tailscale) or
  behind an authenticating proxy. Do not expose it to the open internet as-is.
- **Card photos are sent to Anthropic** for reading. They are kept in Twenty only if you choose
  *Yes* on the first page.
- **Pushes hold counts only**, never names.
- **Run history.** With `saveSuccessfulRuns: false`, n8n does not keep successful runs (which would
  include the photos and contact details). Failed runs are kept so you can debug them.
- A review page left open saves nothing; it ends as "Nothing saved" after 24 hours.
- **Follow-ups** put the contact's name, your next step and where you met into Google Calendar, and
  the morning push sends only a number. Calendar events have no guests, so nobody is ever emailed.
- **Phone contacts** copy the details into your Google account. n8n reads your contact list only to
  skip duplicates, and keeps none of it (successful runs aren't saved).

## How it's built

`build_card_scan.py` generates the whole card-scan workflow (55 nodes with everything on) from code, and the other
`build_*.py` scripts do the same for theirs, so the workflow JSON is never edited by hand: change the script or the config, rebuild, re-import. `card_scan_theme.py`
holds all the CSS. n8n strips classes and scripts from form HTML, so the first two screens are
styled purely from n8n's own markup; the Saved screen is custom HTML. `DESIGN.md` documents the
design system (colours, type, components, rules).

The rules for keep in touch and duplicates are plain JavaScript files with their own tests (made-up
people only). Run them with Node:

```sh
node test_keep_in_touch.js
node test_find_duplicates.js
```

Things worth knowing if you change it:

- n8n ignores the form's custom CSS on "show text" completion pages, so the Saved page's CSS is
  inlined in its HTML.
- Form pages are sandboxed (no `localStorage`), which is why the theme travels in the URL.
- Twenty returns file-upload URLs on its public address; the workflow rewrites them to
  `twentyApiUrl` so n8n can reach them.
- The calendar sync is a 5-minute poll rather than a Twenty webhook: Twenty blocks outbound calls to
  internal addresses by default (SSRF protection), and a poll needs no signing secret. Its time window
  only moves forward after every Calendar change succeeded, so a failed run is retried. New events use
  the task id as their event id, so a retried create can never make a duplicate.
- The phone-contacts duplicate check reads your contact list (People API `connections`, up to 20,000)
  instead of using Google's contact search, which lags minutes behind new contacts and didn't match
  phone numbers written differently.
- n8n's Code-node sandbox has no `URL` class, so the QR-link reader parses addresses itself.
- An n8n HTTP node's *Send Body* switch set by an expression is ignored, so the sync always sends a body.
- Accepting `.pdf` alongside images is deliberate: when a file input accepts images only, newer
  Android Chrome shows a photo picker with no camera option.

## Licence

MIT. See [LICENSE](LICENSE).
