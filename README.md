# Card scan → Twenty

A phone-friendly page that turns a business card into a contact in [Twenty CRM](https://twenty.com).
Take a photo of the card (front, and back if it has one), Claude reads it, you check the details,
and the person (and their company) is saved to Twenty. No card? Skip the photos and type the
details in instead.

It runs entirely inside [n8n](https://n8n.io) as one workflow built from n8n's own Form nodes:
no extra server, no app to install. Save the page to your phone's home screen and it behaves
like an app.

| Scan | Scan (dark) | Check | Saved |
|---|---|---|---|
| ![Scan screen, light theme](docs/screenshots/1-scan-light.png) | ![Scan screen, dark theme](docs/screenshots/2-scan-dark.png) | ![Check the details screen](docs/screenshots/3-check.png) | ![Saved to Twenty screen](docs/screenshots/4-saved.png) |

*Screenshots use made-up test data.*

## What it does

1. **Scan.** Front and back photo slots (on Android, tapping a slot offers the camera), "Where did
   you meet?", optional tags, and whether to keep the card photos in Twenty.
2. **Read.** Both photos go to Claude in one request; it returns only what is printed on the card
   (it is told never to guess). A photo that isn't a card, or a file that isn't an image, is
   flagged and you type the details instead.
3. **Check.** Everything is pre-filled and editable. If Twenty already has the person (same email,
   or same first + last name) you choose to **update** them (empty fields are filled; nothing is
   overwritten) or create a new person. A matching company is linked rather than duplicated.
4. **Save.** Creates or updates the Person, creates or links the Company (new companies get this
   person as main contact), adds a "Met at …" note, and attaches the card photos if you chose to.
5. **Saved.** A summary of exactly what changed, with **Open in Twenty** and **Scan another card**.

Light and dark themes: the page follows the phone's setting; the Light / Dark switch reloads the
page with `?theme=light` or `?theme=dark`. n8n pages can't store anything, so to keep a theme, save
that URL as your home-screen shortcut.

## Requirements

- **n8n** 2.x, self-hosted (built and tested on 2.49.8). The official Docker image includes the
  image library the *Edit Image* node needs.
- **Twenty** with API access (tested on v2.65.0).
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

   `config.json` is git-ignored. Python 3.9+ with no extra packages.
6. **Import.** In n8n: *Import from file* → `card-scan.workflow.json`. Open the *Claude reads card*
   node and one Twenty node (e.g. *Find people*) to confirm they show your credentials, then
   activate the workflow.
7. **Open it on your phone** at `formUrl`, and add it to your home screen.

## Security and privacy

- **Keep the form private.** The form has no login: anyone who can reach the URL can add contacts
  to your CRM and spend your API credit. Put n8n on a private network (a VPN such as Tailscale) or
  behind an authenticating proxy. Do not expose it to the open internet as-is.
- **Card photos are sent to Anthropic** for reading. They are kept in Twenty only if you choose
  *Yes* on the first page.
- **Run history.** With `saveSuccessfulRuns: false`, n8n does not keep successful runs (which would
  include the photos and contact details). Failed runs are kept so you can debug them.
- A review page left open saves nothing; it ends as "Nothing saved" after 24 hours.

## How it's built

`build_card_scan.py` generates the whole workflow (34 nodes) from code, so the workflow JSON is
never edited by hand: change the script or the config, rebuild, re-import. `card_scan_theme.py`
holds all the CSS. n8n strips classes and scripts from form HTML, so the first two screens are
styled purely from n8n's own markup; the Saved screen is custom HTML. `DESIGN.md` documents the
design system (colours, type, components, rules).

Things worth knowing if you change it:

- n8n ignores the form's custom CSS on "show text" completion pages, so the Saved page's CSS is
  inlined in its HTML.
- Form pages are sandboxed (no `localStorage`), which is why the theme travels in the URL.
- Twenty returns file-upload URLs on its public address; the workflow rewrites them to
  `twentyApiUrl` so n8n can reach them.
- Accepting `.pdf` alongside images is deliberate: when a file input accepts images only, newer
  Android Chrome shows a photo picker with no camera option.

## Licence

MIT. See [LICENSE](LICENSE).
