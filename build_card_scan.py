"""Builds the n8n "Card scan" workflow JSON.

Phone page: front/back photos + where met + tags + keep-card -> Claude reads the card ->
Twenty duplicate check -> pre-filled review page -> create/update Company + Person,
"Met at" note, optional card photo attachments, optional follow-up (Twenty task + Google Calendar
event), optional copy in Google Contacts; light/dark theme (card_scan_theme.py) -> link to the record.

Settings come from config.json next to this file (copy config.example.json to start);
without it the example values are used. Output: card-scan.workflow.json next to this file
(holds no keys; credentials are referenced by n8n id/name only; the keys live in n8n's
credential store).
Run:  python build_card_scan.py
"""
import json
import pathlib
import sys
import uuid

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from card_scan_theme import css as theme_css  # noqa: E402

_cfg_file = HERE / "config.json"
if not _cfg_file.exists():
    _cfg_file = HERE / "config.example.json"
    print("config.json not found: building with config.example.json")
CFG = json.loads(_cfg_file.read_text(encoding="utf-8"))
TWENTY = CFG["twentyApiUrl"].rstrip("/")     # how n8n reaches Twenty's API (e.g. internal Docker DNS)
TWENTY_UI = CFG["twentyUiUrl"].rstrip("/")   # where your browser opens Twenty
FORM_URL = CFG["formUrl"]                    # public URL of this form (path must end /form/card-scan)
CRED_TWENTY = {"httpHeaderAuth": CFG["credentials"]["twenty"]}
CRED_ANTHROPIC = {"httpHeaderAuth": CFG["credentials"]["anthropic"]}
ATTACHMENT_FILE_FIELD_ID = CFG["attachmentFileFieldId"]  # attachment.file (FILES) field metadata id
MODEL = CFG.get("model", "claude-opus-5-5")
# Optional custom Person fields in your Twenty; null = not used (website/address then go in the note).
PF = {k: CFG.get("personFields", {}).get(k) for k in ("tags", "website", "address", "source", "addedBy", "cardsGiven", "metThrough")}
PRIMARY = CFG.get("companyPrimaryContact")  # optional Relation field on Company -> Person; standard Twenty has none
TAG_FIELD = PF["tags"]["field"] if PF["tags"] else None
# Optional follow-up: a Twenty task (due date, assigned to you) + an all-day Google Calendar event.
# null/absent = the Check page has no follow-up fields.
FU = CFG.get("followUp")
# Optional: also save the contact to Google Contacts (syncs to the phone's Contacts app).
GC = CFG.get("googleContacts")
FU_JS = json.dumps({k: FU[k] for k in ("assigneeMemberId", "calendarId", "timezone")} if FU else None)

nodes, connections = [], {}
_x = [0]


def node(name, ntype, version, params, **extra):
    _x[0] += 220
    n = {"id": str(uuid.uuid5(uuid.NAMESPACE_URL, "card-scan/" + name)), "name": name,
         "type": ntype, "typeVersion": version, "position": [_x[0], 300], "parameters": params}
    n.update(extra)
    nodes.append(n)
    return name


def link(src, dst, out=0):
    outs = connections.setdefault(src, {"main": []})["main"]
    while len(outs) <= out:
        outs.append([])
    outs[out].append({"node": dst, "type": "main", "index": 0})


def code(name, js):
    return node(name, "n8n-nodes-base.code", 2, {"jsCode": js.strip()})


def if_true(name, expr):
    return node(name, "n8n-nodes-base.if", 2.2, {
        "conditions": {
            "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
            "conditions": [{"id": str(uuid.uuid5(uuid.NAMESPACE_URL, name)), "leftValue": expr,
                            "rightValue": "", "operator": {"type": "boolean", "operation": "true",
                                                           "singleValue": True}}],
            "combinator": "and"},
        "looseTypeValidation": True, "options": {}})


def twenty(name, method, url, body_expr=None, query=None):
    p = {"method": method, "url": url, "authentication": "genericCredentialType",
         "genericAuthType": "httpHeaderAuth", "options": {"timeout": 30000}}
    if query:
        p["sendQuery"] = True
        p["queryParameters"] = {"parameters": [{"name": k, "value": v} for k, v in query]}
    if body_expr:
        p.update({"sendBody": True, "specifyBody": "json", "jsonBody": body_expr})
    return node(name, "n8n-nodes-base.httpRequest", 4.2, p, credentials=CRED_TWENTY)


# ---------------------------------------------------------------- 1. first page
SCAN_FIELDS = [
        # Light / Dark switch: plain links (n8n strips scripts); ?theme= fills the hidden field below.
        {"fieldType": "html", "elementName": "themeSwitch",
         "html": '<div><a href="?theme=light">Light</a><a href="?theme=dark">Dark</a></div>'},
        {"fieldLabel": "Front", "fieldName": "front", "fieldType": "file",
         "multipleFiles": False, "acceptFileTypes": "image/*, .pdf"},
        {"fieldLabel": "Back (optional)", "fieldName": "back", "fieldType": "file",
         "multipleFiles": False, "acceptFileTypes": "image/*, .pdf"},
        {"fieldLabel": "Or a link from their QR code", "fieldName": "qrLink", "fieldType": "text",
         "placeholder": "Paste the link here"},
        {"fieldLabel": "Where did you meet?", "fieldName": "metAt", "fieldType": "text",
         "placeholder": "e.g. Tech meetup, 4 Dec"},
    ] + ([
        {"fieldLabel": PF["tags"]["label"], "fieldName": TAG_FIELD, "fieldType": "checkbox",
         "fieldOptions": {"values": [{"option": o["label"]} for o in PF["tags"]["options"]]}},
    ] if PF["tags"] else []) + [
        {"fieldLabel": "Keep the card photos in Twenty?", "fieldName": "keepCard", "fieldType": "radio",
         "fieldOptions": {"values": [{"option": "No"}, {"option": "Yes"}]}, "defaultValue": "No",
         "requiredField": True},
        {"fieldLabel": "theme", "fieldName": "theme", "fieldType": "hiddenField", "fieldValue": "auto"},
]
# n8n names inputs field-<index>; CSS reads the hidden theme input by that name.
THEME_FIELD = f"field-{[f.get('fieldName') for f in SCAN_FIELDS].index('theme')}"
node("Card scan form", "n8n-nodes-base.formTrigger", 2.6, {
    "authentication": "none",
    "formTitle": "Scan a card",
    "formDescription": "Snap it and we'll read it for you. No card? Skip the photos and type the details next.",
    "formFields": {"values": SCAN_FIELDS},
    "responseMode": "onReceived",
    "options": {"appendAttribution": False, "buttonLabel": "Add by hand", "path": "card-scan",
                "customCss": theme_css("scan", "auto", THEME_FIELD)},
}, webhookId=str(uuid.uuid5(uuid.NAMESPACE_URL, "card-scan/trigger")))

# accept lists .pdf only so Android Chrome shows its Camera menu instead of the photo-only picker;
# anything that isn't an image is ignored here and flagged on the Check page.
if_true("Photo attached?", "={{ Object.values($binary ?? {}).some(b => String(b.mimeType || '').startsWith('image/')) }}")

# ---------------------------------------------------------------- 2. read the card
code("Split photos", r"""
// One item per photo (front, back), each as binary 'data', front first.
const item = $input.first();
const out = Object.keys(item.binary ?? {})
  .filter(k => String(item.binary[k].mimeType || '').startsWith('image/'))
  .map(k => ({
  json: { side: /back/i.test(k) ? 'back' : 'front' }, binary: { data: item.binary[k] } }));
out.sort((a, b) => (a.json.side === 'front' ? 0 : 1) - (b.json.side === 'front' ? 0 : 1));
return out;
""")
node("Shrink photo", "n8n-nodes-base.editImage", 2, {
    "operation": "resize",
    "dataPropertyName": "data",
    "width": 2000, "height": 2000, "resizeOption": "onlyIfLarger",
    "options": {"format": "jpeg", "quality": 85},
})

CARD_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["isBusinessCard", "firstName", "lastName", "jobTitle", "company", "emails", "phones",
                 "website", "linkedin", "street", "city", "state", "postcode", "country", "other"],
    "properties": {
        "isBusinessCard": {"type": "boolean"},
        "firstName": {"type": "string"}, "lastName": {"type": "string"},
        "jobTitle": {"type": "string"}, "company": {"type": "string"},
        "emails": {"type": "array", "items": {"type": "string"}},
        "phones": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["callingCode", "number", "countryCode", "kind"],
            "properties": {"callingCode": {"type": "string"}, "number": {"type": "string"},
                           "countryCode": {"type": "string"},
                           "kind": {"type": "string", "enum": ["mobile", "office", "fax", "other"]}}}},
        "website": {"type": "string"}, "linkedin": {"type": "string"},
        "street": {"type": "string"}, "city": {"type": "string"}, "state": {"type": "string"},
        "postcode": {"type": "string"}, "country": {"type": "string"},
        "other": {"type": "string"},
    },
}
PROMPT = (
    "These are photos of one business card: the front, and the back if it was provided (each is "
    "labelled, and may be rotated or at an angle). Combine what is printed on both sides, and "
    "copy exactly what is printed into the fields. Use an empty string or empty list "
    "for anything that is not on the card - never guess, look up or invent details. "
    "firstName = first given name, lastName = surname; put middle names or nicknames in 'other'. "
    "Phones: 'number' = digits only, without the country code; 'callingCode' like '+1'; "
    "'countryCode' = ISO 3166 alpha-2 like 'US'. A 10-digit number with no country shown is +1 / US. "
    "'website' as printed. 'linkedin' = only a LinkedIn address or profile path that is printed (linkedin.com/in/... or "
    "in/...); any other handle such as @name goes in 'other'. 'country' as a full English name; if the address is clearly in the "
    "United States, use 'United States'. 'other' = anything else worth keeping (tagline, middle "
    "name, social handles), one short line. Set isBusinessCard to false if the photo is not a "
    "business card or is too blurry to read."
)
code("Build Claude request", r"""
// Turns the (shrunk) front/back photos into ONE Claude Messages API request body.
const items = $input.all();
const content = [], photos = [], binary = {};
for (let i = 0; i < items.length; i++) {
  const side = items[i].json.side;
  const buf = await this.helpers.getBinaryDataBuffer(i, 'data');
  const mime = (items[i].binary.data.mimeType || 'image/jpeg').toLowerCase();
  content.push({ type: 'text', text: side === 'back' ? 'Back of the card:' : 'Front of the card:' });
  content.push({ type: 'image', source: { type: 'base64', media_type: mime, data: buf.toString('base64') } });
  photos.push({ side, bytes: buf.length, mime });
  binary[side] = items[i].binary.data;
}
content.push({ type: 'text', text: PROMPT });
const body = {
  model: MODEL,
  'max_tokens': 8000,
  output_config: { effort: 'low', format: { type: 'json_schema', schema: SCHEMA } },
  fallbacks: 'default',
  messages: [{ role: 'user', content }],
};
return [{ json: { body, photos }, binary }];
""".replace("SCHEMA", json.dumps(CARD_SCHEMA)).replace("PROMPT", json.dumps(PROMPT)).replace("MODEL", json.dumps(MODEL)))

node("Claude reads card", "n8n-nodes-base.httpRequest", 4.2, {
    "method": "POST", "url": "https://api.anthropic.com/v1/messages",
    "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
    "sendHeaders": True, "headerParameters": {"parameters": [
        {"name": "anthropic-version", "value": "2026-10-21"},
        {"name": "anthropic-beta", "value": "server-side-fallback-2026-07-01"}]},
    "sendBody": True, "specifyBody": "json", "jsonBody": "={{ JSON.stringify($json.body) }}",
    "options": {"timeout": 120000, "response": {"response": {"neverError": True}}},
}, credentials=CRED_ANTHROPIC, onError="continueRegularOutput")

# ---------------------------------------------------------------- 2b. or read a QR-code link
# The link comes from a stranger's QR code, so it is fetched only if it is a public web address
# (http/https, a real domain name; no IP addresses, no internal or tailnet names), every redirect
# is checked the same way, and slow or huge pages are cut off. A contact text (vCard/MeCard) in the
# QR itself, or a contact file the page offers, is read exactly; otherwise Claude reads the page text.
if_true("QR link?", "={{ !!String($('Card scan form').first().json.qrLink || '').trim() }}")
LINK_PROMPT = (
    "This is the text of a web page that someone shared through a QR code as their digital "
    "business card or profile. Copy the card owner's details exactly as shown into the fields. "
    "Use an empty string or empty list for anything not shown - never guess, look up or invent. "
    "Ignore details of the card company itself (e.g. 'Made with ...', the app's own links). "
    "Phones: 'number' = digits only, without the country code; 'callingCode' like '+1'; "
    "'countryCode' = ISO 3166 alpha-2. 'other' = anything else worth keeping, one short line. "
    "Set isBusinessCard to false if the page shows no person's contact details."
)
code("Read the link", r"""
const raw = String($('Card scan form').first().json.qrLink || '').trim();
const BAD_HOST = /(^localhost$|\.local$|\.localhost$|\.internal$|\.lan$|\.home$|\.arpa$|\.ts\.net$|\.test$|\.invalid$)/i;
// n8n's Code sandbox has no URL class, so addresses are parsed here.
const parse = u => {
  const m = String(u).match(/^(https?):\/\/([^\/?#]*)([^#]*)/i);
  if (!m || m[2].includes('@')) return null;
  const hp = m[2].match(/^([^:\[\]]+)(?::(\d+))?$/); if (!hp) return null;
  return { scheme: m[1].toLowerCase(), host: hp[1].toLowerCase(), port: hp[2] || '', rest: m[3] || '/' };
};
const resolve = (ref, base) => {
  ref = String(ref).trim();
  if (/^https?:\/\//i.test(ref)) return ref;
  const b = parse(base); if (!b) return '';
  const origin = `${b.scheme}://${b.host}${b.port ? ':' + b.port : ''}`;
  if (ref.startsWith('//')) return b.scheme + ':' + ref;
  if (ref.startsWith('/')) return origin + ref;
  const path = b.rest.startsWith('/') ? b.rest : '/' + b.rest;
  return origin + path.split('?')[0].replace(/[^/]*$/, '') + ref;
};
const safe = u => {
  const x = parse(u); if (!x) return null;
  const h = x.host;
  if (!h.includes('.') || /^[\d.]+$/.test(h) || BAD_HOST.test(h)) return null;
  if (x.port && !['80', '443'].includes(x.port)) return null;
  return `${x.scheme}://${h}${x.port ? ':' + x.port : ''}${x.rest.startsWith('/') ? x.rest : '/' + x.rest}`;
};
const get = async (u) => {           // follows up to 5 redirects, checking each one
  for (let i = 0; i < 6; i++) {
    const ok = safe(u); if (!ok) return { blocked: true };
    const r = await this.helpers.httpRequest({ url: ok, method: 'GET', returnFullResponse: true,
      ignoreHttpStatusErrors: true, disableFollowRedirect: true, timeout: 10000, encoding: 'text',
      headers: { 'User-Agent': 'Mozilla/5.0 (Linux; Android 14) card-scan', Accept: 'text/html,text/vcard,*/*' } });
    const loc = r.headers && (r.headers.location || r.headers.Location);
    if (r.statusCode >= 300 && r.statusCode < 400 && loc) { u = resolve(loc, ok); continue; }
    const body = typeof r.body === 'string' ? r.body : Buffer.isBuffer(r.body) ? r.body.toString('utf8') : JSON.stringify(r.body ?? '');
    return { status: r.statusCode, url: ok, type: String(r.headers['content-type'] || ''), body: body.slice(0, 400000) };
  }
  return { blocked: true };
};
// ---- vCard / MeCard -> the same shape Claude returns for a card
const splitPhone = v => {
  const d = String(v).replace(/[^\d+]/g, ''), plus = d.startsWith('+'), n = d.replace(/\D/g, '');
  if (!n) return null;
  if (!plus || (n.length === 11 && n[0] === '1')) return { callingCode: '+1', number: n.replace(/^1(?=\d{10}$)/, ''), countryCode: 'US', kind: 'other' };
  const cc = n.length > 10 ? n.slice(0, n.length - 10) : '';
  return { callingCode: cc ? '+' + cc : '+1', number: cc ? n.slice(cc.length) : n, countryCode: '', kind: 'other' };
};
const blank = () => ({ isBusinessCard: true, firstName: '', lastName: '', jobTitle: '', company: '', emails: [], phones: [],
  website: '', linkedin: '', street: '', city: '', state: '', postcode: '', country: '', other: '' });
const unesc = v => v.replace(/\\n/gi, ' ').replace(/\\([,;\\])/g, '$1').trim();
const vcard = text => {
  const x = blank(); let fn = '';
  const lines = text.replace(/\r\n?/g, '\n').replace(/\n[ \t]/g, '').split('\n');
  for (const line of lines) {
    const i = line.indexOf(':'); if (i < 0) continue;
    const key = line.slice(0, i).split(';')[0].split('.').pop().toUpperCase(), params = line.slice(0, i).toUpperCase();
    const val = line.slice(i + 1);
    if (key === 'N') { const [l, f] = val.split(';'); x.lastName = unesc(l || ''); x.firstName = unesc(f || ''); }
    else if (key === 'FN') fn = unesc(val);
    else if (key === 'ORG') x.company = unesc(val.split(';')[0]);
    else if (key === 'TITLE') x.jobTitle = unesc(val);
    else if (key === 'EMAIL') x.emails.push(unesc(val));
    else if (key === 'TEL') { const p = splitPhone(val.replace(/^tel:/i, '')); if (p) { p.kind = /FAX/.test(params) ? 'fax' : /CELL/.test(params) ? 'mobile' : /WORK/.test(params) ? 'office' : 'other'; x.phones.push(p); } }
    else if (key === 'URL' || key === 'X-SOCIALPROFILE') { const u = unesc(val); if (/linkedin\.com/i.test(u)) x.linkedin = x.linkedin || u; else if (key === 'URL') x.website = x.website || u; }
    else if (key === 'ADR') { const a = val.split(';').map(unesc); x.street = a[2] || ''; x.city = a[3] || ''; x.state = a[4] || ''; x.postcode = a[5] || ''; x.country = a[6] || ''; }
    else if (key === 'NOTE') x.other = unesc(val).slice(0, 200);
  }
  if (!x.firstName && !x.lastName && fn) { const parts = fn.split(/\s+/); x.firstName = parts.shift() || ''; x.lastName = parts.join(' '); }
  return x;
};
const mecard = text => {
  const x = blank();
  for (const part of text.replace(/^MECARD:/i, '').split(/;(?=[A-Z\-]+:)/)) {
    const i = part.indexOf(':'); if (i < 0) continue;
    const k = part.slice(0, i).toUpperCase(), v = part.slice(i + 1).replace(/;+$/, '').trim();
    if (k === 'N') { const [l, f] = v.split(','); x.lastName = (l || '').trim(); x.firstName = (f || '').trim(); }
    else if (k === 'EMAIL') x.emails.push(v);
    else if (k === 'TEL') { const p = splitPhone(v); if (p) x.phones.push(p); }
    else if (k === 'URL') { if (/linkedin\.com/i.test(v)) x.linkedin = v; else x.website = v; }
    else if (k === 'ORG') x.company = v;
    else if (k === 'TITLE') x.jobTitle = v;
    else if (k === 'ADR') x.street = v;
    else if (k === 'NOTE') x.other = v.slice(0, 200);
  }
  return x;
};
const done = (how, x, extra = {}) => [{ json: { how, x, ...extra } }];
if (/^BEGIN:VCARD/i.test(raw)) return done('contact', vcard(raw));
if (/^MECARD:/i.test(raw)) return done('contact', mecard(raw));
let link = raw.replace(/^(?!https?:\/\/)/i, 'https://');
const host = (parse(link) || {}).host || '';
if (/(^|\.)linkedin\.com$/.test(host)) return done('linkedin', { ...blank(), linkedin: link });
const page = await get(link).catch(e => ({ error: String(e.message || e).slice(0, 120) }));
if (page.blocked) return done('blocked', blank(), { link });
if (page.error || !page.status || page.status >= 400) return done('failed', blank(), { link, why: page.error || ('HTTP ' + page.status) });
if (/^\s*BEGIN:VCARD/i.test(page.body)) return done('contact', vcard(page.body), { link });
// The page may offer a contact file ("Save contact"): read that exactly.
const hrefs = [...page.body.matchAll(/href\s*=\s*["']([^"']+)["']/gi)].map(m => m[1].replace(/&amp;/g, '&'));
const vcf = hrefs.find(h => /\.vcf(\?|#|$)|vcard/i.test(h) && !/^(javascript|data):/i.test(h));
if (vcf) {
  const f = await get(resolve(vcf, page.url)).catch(() => ({}));
  if (f.body && /^\s*BEGIN:VCARD/i.test(f.body)) return done('contact', vcard(f.body), { link });
}
// Otherwise Claude reads the page's visible text.
const text = page.body.replace(/<(script|style|noscript|svg|template)[\s\S]*?<\/\1>/gi, ' ')
  .replace(/<a\s[^>]*href\s*=\s*["']([^"']+)["'][^>]*>/gi, ' [link: $1] ')
  .replace(/<[^>]+>/g, ' ').replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim().slice(0, 20000);
if (text.length < 20) return done('failed', blank(), { link, why: 'empty page' });
const body = { model: MODEL, 'max_tokens': 8000,
  output_config: { effort: 'low', format: { type: 'json_schema', schema: SCHEMA } }, fallbacks: 'default',
  messages: [{ role: 'user', content: [{ type: 'text', text: `Page address: ${page.url}\n\nPage text:\n${text}` }, { type: 'text', text: PROMPT }] }] };
return [{ json: { how: 'claude', link, body } }];
""".replace("SCHEMA", json.dumps(CARD_SCHEMA)).replace("PROMPT", json.dumps(LINK_PROMPT)).replace("MODEL", json.dumps(MODEL)))
if_true("Ask Claude?", "={{ $json.how === 'claude' }}")

# ---------------------------------------------------------------- 3. tidy + duplicate check
code("Tidy details", r"""
// Normalise what Claude read (or nothing, if no photo) and build Twenty look-up filters.
let x = {}, readStatus = 'nophoto';
const viaLink = $('Read the link').isExecuted ? $('Read the link').first().json : null;
if (viaLink && viaLink.how !== 'claude') {
  x = viaLink.x;
  readStatus = { contact: 'link', linkedin: 'linkedin', blocked: 'linkblocked', failed: 'linkfail' }[viaLink.how] || 'linkfail';
} else if ($('Claude reads card').isExecuted) {
  const r = $('Claude reads card').first().json;
  const t = (r.content || []).find(b => b.type === 'text');
  if (r.stop_reason === 'end_turn' && t) {
    try { x = JSON.parse(t.text); readStatus = x.isBusinessCard === false ? 'unreadable' : 'ok'; }
    catch (e) { readStatus = 'error'; }
  } else { readStatus = 'error'; }
  if (viaLink) { readStatus = readStatus === 'ok' ? 'link' : 'linkfail'; if (readStatus === 'linkfail') x = {}; }
}
// A file was attached but none of it was a photo (e.g. a PDF picked by mistake).
if (readStatus === 'nophoto' && Object.keys($('Card scan form').first().binary ?? {}).length) readStatus = 'notphoto';
const s = v => (typeof v === 'string' ? v.trim() : '');
const emails = (x.emails || []).map(e => s(e).toLowerCase()).filter(e => /.+@.+\..+/.test(e));
const phones = (x.phones || []).filter(p => p && p.kind !== 'fax' && s(p.number))
  .map(p => `${s(p.callingCode) || '+1'} ${s(p.number).replace(/\D/g, '')}`);
// Only a real LinkedIn address goes in the LinkedIn box; any other handle (@name) moves to the note.
let li = s(x.linkedin), more = s(x.other);
if (li && !/(^|[\/.])linkedin\.com\/\S+$/i.test(li) && !/^\/?in\/[^\s\/]+\/?$/i.test(li)) {
  if (!more.toLowerCase().includes(li.toLowerCase())) more = [more, `Social: ${li}`].filter(Boolean).join('; ');
  li = '';
}
const site = s(x.website).replace(/^https?:\/\//i, '').replace(/^www\./i, '').replace(/\/+$/, '');
const FREE = ['gmail.com','googlemail.com','yahoo.com','hotmail.com','outlook.com','live.com','icloud.com',
  'me.com','aol.com','proton.me','protonmail.com','msn.com','comcast.net','verizon.net'];
let domain = site.split('/')[0].toLowerCase();
if (!domain && emails[0]) { const d = emails[0].split('@')[1]; if (!FREE.includes(d)) domain = d; }
const d = {
  firstName: s(x.firstName), lastName: s(x.lastName), jobTitle: s(x.jobTitle), company: s(x.company),
  email: emails[0] || '', email2: emails[1] || '', phone: phones[0] || '', phone2: phones[1] || '',
  website: site, linkedin: li, street: s(x.street), city: s(x.city), state: s(x.state),
  postcode: s(x.postcode), country: s(x.country), other: more,
};
const q = v => '"' + v.replace(/["\\]/g, '') + '"';
// Nothing to look up: filters that can never match (Twenty rejects a nil-UUID id filter).
const either = (parts, none) => parts.length === 0 ? none : parts.length === 1 ? parts[0] : `or(${parts.join(',')})`;
const p = [];
if (d.email) p.push(`emails.primaryEmail[ilike]:${q(d.email)}`);
if (d.firstName && d.lastName) p.push(`and(name.firstName[ilike]:${q(d.firstName)},name.lastName[ilike]:${q(d.lastName)})`);
const c = [];
if (domain) c.push(`domainName.primaryLinkUrl[ilike]:${q('%' + domain + '%')}`);
if (d.company) c.push(`name[ilike]:${q(d.company)}`);
const sides = $('Build Claude request').isExecuted ? $('Build Claude request').first().json.photos.map(p => p.side) : [];
return [{ json: { d, domain, readStatus, sides, peopleFilter: either(p, 'emails.primaryEmail[eq]:"no-match@invalid"'), companyFilter: either(c, 'name[eq]:"__no_match__"') } }];
""")

twenty("Find people", "GET", f"{TWENTY}/rest/people",
       query=[("filter", "={{ $('Tidy details').first().json.peopleFilter }}"), ("limit", "5")])
twenty("Find companies", "GET", f"{TWENTY}/rest/companies",
       query=[("filter", "={{ $('Tidy details').first().json.companyFilter }}"), ("limit", "5")])

# Optional: everyone in Twenty, for the "Introduced by" list (60 per call, Twenty's page size). If this read fails
# the scan goes on and the box is simply left out: it must never cost you a scanned card.
if PF["metThrough"]:
    twenty("Read everyone", "GET", f"{TWENTY}/rest/people", query=[("limit", "60"), ("depth", "0")])
    nodes[-1].update({"executeOnce": True, "onError": "continueRegularOutput"})
    nodes[-1]["parameters"]["options"]["pagination"] = {"pagination": {
        "paginationMode": "updateAParameterInEachRequest",
        "parameters": {"parameters": [{"type": "qs", "name": "starting_after", "value": "={{ $response.body.pageInfo.endCursor }}"}]},
        "paginationCompleteWhen": "other", "completeExpression": "={{ !$response.body.pageInfo.hasNextPage }}",
        "limitPagesFetched": True, "maxRequests": 50}}

# ---------------------------------------------------------------- 4. review page
code("Prepare review", r"""
const t = $('Tidy details').first().json, d = t.d;
const people = ($('Find people').first().json.data || {}).people || [];
const companies = ($('Find companies').first().json.data || {}).companies || [];
const form = $('Card scan form').first().json;
const theme = ['light', 'dark'].includes(form.theme) ? form.theme : 'auto';
const themeQ = theme === 'auto' ? '' : `?theme=${theme}`;
const CSS = CSSJSON;
const CARDS = CARDSJSON;  // optional: which of your own cards you gave (null = not asked)
const INTRO = INTROJSON;  // optional: who introduced you (null = not asked)
const esc = v => String(v ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const both = t.sides.includes('front') && t.sides.includes('back');
const titles = { ok: both ? 'Read from front and back' : 'Claude read the card', nophoto: 'No photo',
  notphoto: "That file wasn't a photo", unreadable: "Couldn't read the photo", error: 'Reading the card failed',
  link: 'Read from their link', linkedin: 'LinkedIn link saved', linkfail: "Couldn't read that link",
  linkblocked: "That link can't be opened" };
const msgs = {
  ok: "Check each box and fix anything that's wrong. Empty boxes weren't on the card.",
  nophoto: 'Type the details below.',
  notphoto: 'Type the details below, or go back and take a photo of the card.',
  unreadable: 'It was blurry or not a card. Type the details below, or go back and retake it.',
  error: 'Type the details below, or go back and try again.',
  link: "Check each box and fix anything that's wrong. Empty boxes weren't on their card.",
  linkedin: "LinkedIn doesn't share details with other apps. Type their name and anything else you know below.",
  linkfail: 'The page gave nothing to read. Type the details below.',
  linkblocked: 'Only public web addresses are opened, for safety. Type the details below.',
};
const fields = [{ fieldType: 'html', elementName: 'status', html: `<div><h4>${esc(titles[t.readStatus])}</h4><p>${esc(msgs[t.readStatus])}</p></div>` }];
const personLabel = p => {
  const n = `${p.name?.firstName ?? ''} ${p.name?.lastName ?? ''}`.trim() || '(no name)';
  return `Update ${n} (${p.emails?.primaryEmail || 'no email'})`;
};
if (people.length || companies.length) {
  let h = '<div><h5>Already in Twenty</h5>';
  if (people.length) h += `<p>${people.map(p => esc(personLabel(p).replace(/^Update /, ''))).join('; ')}. Choose below: update that record (fills empty boxes only) or create a new person.</p>`;
  if (companies.length) h += `<p>Company: ${companies.map(c => esc(c.name)).join('; ')}. Keep the Company box spelled the same to link to it.</p>`;
  fields.push({ fieldType: 'html', elementName: 'match', html: h + '</div>' });
}
const personOptions = people.map(personLabel).concat(['Create a new person']);
if (people.length) fields.push({ fieldLabel: 'Save as', fieldName: 'saveAs', fieldType: 'radio', requiredField: true,
  fieldOptions: { values: personOptions.map(o => ({ option: o })) }, defaultValue: personOptions[0] });
const note = [form.metAt ? `Met at: ${form.metAt}` : '', d.other].filter(Boolean).join('\n');
const f = (label, name, value, type = 'text', placeholder = '') => {
  if (!value && (t.readStatus === 'ok' || t.readStatus === 'link')) placeholder = 'Not on the card';
  return { fieldLabel: label, fieldName: name, fieldType: type, defaultValue: value ?? '', ...(placeholder ? { placeholder } : {}) };
};
// "Introduced by": everyone by name; people who share a name also show their job title or email.
const everyone = INTRO ? $('Read everyone').all().flatMap(i => (i.json.data || {}).people || []) : [];
const tidy = v => String(v ?? '').replace(/\s+/g, ' ').trim();
const nameOf = p => tidy(`${p.name?.firstName ?? ''} ${p.name?.lastName ?? ''}`) || tidy(p.emails?.primaryEmail);
const times = {}; everyone.forEach(p => { times[nameOf(p)] = (times[nameOf(p)] || 0) + 1; });
const used = new Set(['No one']);
const introducers = everyone.filter(nameOf).sort((a, b) => nameOf(a).localeCompare(nameOf(b))).map(p => {
  let label = nameOf(p);
  if (times[label] > 1) label = `${label} (${tidy(p.jobTitle) || tidy(p.emails?.primaryEmail) || 'no details'})`;
  for (let base = label, n = 2; used.has(label); n++) label = `${base} #${n}`;
  used.add(label);
  return { id: p.id, name: nameOf(p), label };
});
const h3 = (name, text) => ({ fieldType: 'html', elementName: name, html: `<h3>${text}</h3>` });
fields.push(
  h3('gName', 'Name'), f('First name', 'firstName', d.firstName), f('Last name', 'lastName', d.lastName),
  h3('gWork', 'Work'), f('Job title', 'jobTitle', d.jobTitle),
  f('Company', 'company', companies.length && d.company && companies[0].name.toLowerCase() === d.company.toLowerCase() ? companies[0].name : d.company),
  h3('gContact', 'Contact'), f('Email', 'email', d.email, 'text', 'name@example.com'), f('Second email', 'email2', d.email2),
  f('Phone', 'phone', d.phone, 'text', '+1 212 555 0100'), f('Second phone', 'phone2', d.phone2, 'text', '+1 917 555 0100'),
  h3('gOnline', 'Online'), f('Website', 'website', d.website), f('LinkedIn', 'linkedin', d.linkedin),
  h3('gAddress', 'Address'), f('Street', 'street', d.street), f('City', 'city', d.city), f('State / region', 'state', d.state),
  f('Postcode', 'postcode', d.postcode), f('Country', 'country', d.country),
  h3('gNote', 'Note'), f('Anything else', 'note', note, 'textarea'),
  // Optional: who introduced you (a link to another Person).
  ...(introducers.length ? [h3('gIntro', 'Introduction'),
    { fieldLabel: INTRO.label, fieldName: 'introducedBy', fieldType: 'dropdown', defaultValue: 'No one',
      fieldOptions: { values: ['No one', ...introducers.map(x => x.label)].map(o => ({ option: o })) } }] : []),
  // Optional: which of your own cards you gave them (a Person multi-select).
  ...(CARDS ? [h3('gCards', 'Your card'),
    { fieldLabel: CARDS.label, fieldName: 'cardsGiven', fieldType: 'checkbox',
      fieldOptions: { values: CARDS.options.map(o => ({ option: o.label })) } }] : []),
  ...(FOLLOW ? [h3('gFollow', 'Follow-up'),
    { fieldLabel: 'Next step', fieldName: 'nextStep', fieldType: 'text', placeholder: 'e.g. Send the proposal' },
    { fieldLabel: 'Follow up', fieldName: 'followUp', fieldType: 'dropdown', defaultValue: 'No reminder',
      fieldOptions: { values: ['No reminder', 'Tomorrow', 'In 3 days', 'In 1 week', 'In 2 weeks', 'Pick a date'].map(o => ({ option: o })) } },
    { fieldLabel: 'Date, if you chose Pick a date', fieldName: 'followDate', fieldType: 'date' }] : []),
  ...(CONTACTS ? [h3('gPhone', 'Phone contacts'),
    { fieldLabel: 'Add to my phone contacts?', fieldName: 'addContact', fieldType: 'radio', requiredField: true,
      fieldOptions: { values: [{ option: 'No' }, { option: 'Yes' }] }, defaultValue: 'CONTACT_DEFAULT' }] : []),
  // Only a real submit carries action=Save; a page left open times out to "Nothing saved".
  { fieldLabel: 'action', fieldName: 'action', fieldType: 'hiddenField', fieldValue: 'Save' },
  { fieldType: 'html', elementName: 'cancel', html: `<p><a href="FORM_URL${themeQ}">Cancel, save nothing</a></p>` },
);
const pair = ['firstName', 'lastName'].map(n => fields.findIndex(x => x.fieldName === n));
const reviewCss = CSS.review[theme] + `.inputs-wrapper>div:has(#field-${pair[0]}),.inputs-wrapper>div:has(#field-${pair[1]}){grid-column:auto}`;
return [{ json: { reviewFields: fields, people, companies, personOptions, introducers, theme, themeQ,
                  css: { review: reviewCss, saved: CSS.saved[theme] } } }];
""".replace("CSSJSON", json.dumps({p: {m: theme_css(p, m) for m in ("auto", "light", "dark")} for p in ("review", "saved")}))
   .replace("FORM_URL", FORM_URL).replace("FOLLOW ?", "true ?" if FU else "false ?")
   .replace("CONTACTS ?", "true ?" if GC else "false ?")
   .replace("CARDSJSON", json.dumps(PF["cardsGiven"])).replace("INTROJSON", json.dumps(PF["metThrough"]))
   .replace("CONTACT_DEFAULT", "Yes" if GC and GC.get("defaultYes") else "No"))

node("Review page", "n8n-nodes-base.form", 2.5, {
    "operation": "page", "defineForm": "json",
    "jsonOutput": "={{ JSON.stringify($json.reviewFields) }}",
    "options": {"formTitle": "Check the details", "formDescription": "Fix anything that's wrong, then save.",
                "buttonLabel": "Save to Twenty", "customCss": "={{ $json.css.review }}"},
    # An abandoned review page (phone closed, or Cancel) ends as "Nothing saved" after a day.
    "limitWaitTime": True, "limitType": "afterTimeInterval", "resumeAmount": 24, "resumeUnit": "hours",
}, webhookId=str(uuid.uuid5(uuid.NAMESPACE_URL, "card-scan/review")))

if_true("Save?", "={{ [].concat($json.action ?? []).includes('Save') }}")
node("Nothing saved", "n8n-nodes-base.form", 2.5, {
    "operation": "completion", "respondWith": "showText",
    "limitWaitTime": True, "limitType": "afterTimeInterval", "resumeAmount": 10, "resumeUnit": "minutes",
    "responseText": ('=<style>{{ $("Prepare review").first().json.css.saved }}</style><main class="cs"><div class="cs-steps"></div><div class="cs-head"><h1>Nothing saved</h1>'
                     '<p class="cs-sub">Nothing was written to Twenty.</p></div>'
                     f'<a class="cs-btn" href="{FORM_URL}{{{{ $(\'Prepare review\').first().json.themeQ }}}}">Scan a card</a></main>'),
}, webhookId=str(uuid.uuid5(uuid.NAMESPACE_URL, "card-scan/cancel")))

# ---------------------------------------------------------------- 5. plan the writes
# Look again with what was finally typed: the first lookup ran on the card (or on nothing, with no
# photo), so a typed email or company already in Twenty would otherwise make a duplicate that
# Twenty rejects (emails and company domains are unique).
code("Check again", r"""
const r = $('Review page').first().json;
const s = v => (typeof v === 'string' ? v.trim() : '');
const q = v => '"' + v.replace(/["\\]/g, '') + '"';
const emails = [s(r.email), s(r.email2)].map(v => v.toLowerCase()).filter(Boolean);
const FREE = ['gmail.com','googlemail.com','yahoo.com','hotmail.com','outlook.com','live.com','icloud.com',
  'me.com','aol.com','proton.me','protonmail.com','msn.com','comcast.net','verizon.net'];
let domain = s(r.website).replace(/^https?:\/\//i, '').replace(/^www\./i, '').split('/')[0].toLowerCase();
if (!domain && emails[0] && !FREE.includes(emails[0].split('@')[1])) domain = emails[0].split('@')[1];
const p = emails.map(e => `emails.primaryEmail[ilike]:${q(e)}`);
const c = [];
if (domain) c.push(`domainName.primaryLinkUrl[ilike]:${q('%' + domain + '%')}`);
if (s(r.company)) c.push(`name[ilike]:${q(s(r.company))}`);
const either = (parts, none) => parts.length === 0 ? none : parts.length === 1 ? parts[0] : `or(${parts.join(',')})`;
return [{ json: { domain, peopleFilter: either(p, 'emails.primaryEmail[eq]:"no-match@invalid"'),
                  companyFilter: either(c, 'name[eq]:"__no_match__"') } }];
""")
twenty("People by typed email", "GET", f"{TWENTY}/rest/people",
       query=[("filter", "={{ $('Check again').first().json.peopleFilter }}"), ("limit", "5")])
twenty("Companies by typed details", "GET", f"{TWENTY}/rest/companies",
       query=[("filter", "={{ $('Check again').first().json.companyFilter }}"), ("limit", "5")])

code("Plan the save", r"""
const r = { ...$('Review page').first().json };
const prep = $('Prepare review').first().json;
const form = $('Card scan form').first().json;
const s = v => (typeof v === 'string' ? v.trim() : '');
const PF = PFJSON;  // optional custom Person fields (null = not used)
const TAG = PF.tags ? Object.fromEntries(PF.tags.options.map(o => [o.label, o.value])) : {};
const chosen = PF.tags ? [].concat(form[PF.tags.field] || []).map(v => TAG[v]).filter(Boolean) : [];
const CARD = PF.cardsGiven ? Object.fromEntries(PF.cardsGiven.options.map(o => [o.label, o.value])) : {};
const cardLabels = PF.cardsGiven ? [].concat(r.cardsGiven || []).filter(v => CARD[v]) : [];
const cards = cardLabels.map(v => CARD[v]);
const phone = v => {
  v = s(v); if (!v) return null;
  const m = v.match(/^\+(\d{1,3})[\s-]*(.*)$/);
  const calling = m ? '+' + m[1] : '+1';
  const number = (m ? m[2] : v).replace(/\D/g, '').replace(calling === '+1' ? /^1(?=\d{10}$)/ : /^$/, '');
  const cc = { '+1': 'US', '+44': 'GB', '+33': 'FR', '+49': 'DE', '+61': 'AU', '+353': 'IE', '+91': 'IN' }[calling] || '';
  return number ? { number, callingCode: calling, countryCode: cc } : null;
};
const url = v => { v = s(v); return v ? v.replace(/^(?!https?:\/\/)/i, 'https://') : ''; };
// Twenty refuses the whole person if one link is not a real address, so such an entry is kept in the note instead.
if (/^\/?in\/[^\s\/]+\/?$/i.test(s(r.linkedin))) r.linkedin = 'https://www.linkedin.com/' + s(r.linkedin).replace(/^\//, '');
const isLink = v => /^https?:\/\/([\p{L}\p{N}]([\p{L}\p{N}-]*[\p{L}\p{N}])?\.)+(\p{L}{2,}|xn--[a-z0-9-]+)(:\d+)?([\/?#]\S*)?$/iu.test(url(v));
const notLinks = [];
for (const [k, label] of [['linkedin', 'LinkedIn'], ['website', 'Website']])
  if (s(r[k]) && !isLink(r[k])) { notLinks.push(`${label}, as written: ${s(r[k])}`); r[k] = ''; }
const bare = v => s(v).replace(/^https?:\/\//i, '').replace(/^www\./i, '').replace(/\/.*$/, '').toLowerCase();
const emails = [s(r.email).toLowerCase(), s(r.email2).toLowerCase()].filter(Boolean);
const phones = [phone(r.phone), phone(r.phone2)].filter(Boolean);
const addr = { addressStreet1: s(r.street), addressCity: s(r.city), addressState: s(r.state),
               addressPostcode: s(r.postcode), addressCountry: s(r.country) };

// Which person? The one chosen on the Check page; else anyone who already has a typed email
// (Twenty allows one person per email, so that person is updated: empty boxes filled only).
const idx = prep.personOptions.indexOf([].concat(r.saveAs ?? [])[0]);
const chosenPerson = idx >= 0 && idx < prep.people.length ? prep.people[idx] : null;
const byEmail = ($('People by typed email').first().json.data || {}).people || [];
const emailOwner = byEmail.find(x => [x.emails?.primaryEmail, ...(x.emails?.additionalEmails || [])]
  .some(e => emails.includes(s(e).toLowerCase())));
const existing = chosenPerson || emailOwner || null;
const foundByEmail = !chosenPerson && !!emailOwner;

// Who introduced you: the one picked, unless that is this same person. An introducer already saved is kept.
const intro = PF.metThrough ? prep.introducers.find(x => x.label === [].concat(r.introducedBy ?? [])[0] && x.id !== existing?.id) || null : null;
const introKey = PF.metThrough ? PF.metThrough.field + 'Id' : '';
const introKept = !!(intro && existing && existing[introKey]);
const introducer = intro && { name: intro.name, saved: !introKept || existing[introKey] === intro.id };

// Which company? Exact (case-insensitive) name match, or the same website domain, among the
// companies found on the card or by the typed details; else create one.
const cname = s(r.company);
const again = ($('Companies by typed details').first().json.data || {}).companies || [];
const pool = [...prep.companies, ...again];
const typedDomain = $('Check again').first().json.domain;
const match = pool.find(c => (c.name || '').toLowerCase() === cname.toLowerCase())
  || (typedDomain ? pool.find(c => bare(c.domainName?.primaryLinkUrl) === typedDomain) : null);
const needCompany = !!cname && (!existing || !existing.companyId);
const createCompany = needCompany && !match;
const companyId = needCompany && match ? match.id : null;
const domain = bare(r.website) || (emails[0] && !/@(gmail|googlemail|yahoo|hotmail|outlook|live|icloud|me|aol|msn)\./.test(emails[0]) ? emails[0].split('@')[1] : '');
const companyBody = { name: cname, ...(domain ? { domainName: { primaryLinkUrl: domain } } : {}) };

let personBody, mode, personId = null;
if (!existing) {
  mode = 'create';
  personBody = {
    name: { firstName: s(r.firstName), lastName: s(r.lastName) },
    jobTitle: s(r.jobTitle),
    emails: { primaryEmail: emails[0] || '', additionalEmails: emails.slice(1) },
    phones: phones.length ? { primaryPhoneNumber: phones[0].number, primaryPhoneCallingCode: phones[0].callingCode,
      primaryPhoneCountryCode: phones[0].countryCode, additionalPhones: phones.slice(1) } : undefined,
    ...(PF.website && r.website ? { [PF.website]: { primaryLinkUrl: bare(r.website) } } : {}),
    linkedinLink: r.linkedin ? { primaryLinkUrl: url(r.linkedin) } : undefined,
    ...(PF.address && Object.values(addr).some(Boolean) ? { [PF.address]: addr } : {}),
    ...(PF.tags ? { [PF.tags.field]: chosen } : {}),
    ...(PF.cardsGiven && cards.length ? { [PF.cardsGiven.field]: cards } : {}),
    ...(intro ? { [introKey]: intro.id } : {}),
    ...(PF.source ? { [PF.source.field]: PF.source.value } : {}),
    ...(PF.addedBy ? { [PF.addedBy.field]: PF.addedBy.value } : {}),
  };
} else {
  // Fill empty fields only; never overwrite. New emails/phones are added as extras.
  mode = 'update'; personId = existing.id;
  const e = existing; personBody = {};
  const nm = e.name || {};
  if (!s(nm.firstName) && s(r.firstName) || !s(nm.lastName) && s(r.lastName))
    personBody.name = { firstName: s(nm.firstName) || s(r.firstName), lastName: s(nm.lastName) || s(r.lastName) };
  if (!s(e.jobTitle) && s(r.jobTitle)) personBody.jobTitle = s(r.jobTitle);
  const have = [s(e.emails?.primaryEmail).toLowerCase(), ...(e.emails?.additionalEmails || []).map(x => s(x).toLowerCase())].filter(Boolean);
  const newE = emails.filter(x => !have.includes(x));
  if (newE.length) personBody.emails = have.length
    ? { primaryEmail: e.emails.primaryEmail, additionalEmails: [...(e.emails.additionalEmails || []), ...newE] }
    : { primaryEmail: newE[0], additionalEmails: newE.slice(1) };
  const digits = [s(e.phones?.primaryPhoneNumber), ...(e.phones?.additionalPhones || []).map(p => s(p.number))].map(x => x.replace(/\D/g, '')).filter(Boolean);
  const newP = phones.filter(p => !digits.includes(p.number));
  if (newP.length) personBody.phones = digits.length
    ? { ...e.phones, additionalPhones: [...(e.phones.additionalPhones || []), ...newP] }
    : { primaryPhoneNumber: newP[0].number, primaryPhoneCallingCode: newP[0].callingCode,
        primaryPhoneCountryCode: newP[0].countryCode, additionalPhones: newP.slice(1) };
  if (PF.website && !s(e[PF.website]?.primaryLinkUrl) && s(r.website)) personBody[PF.website] = { primaryLinkUrl: bare(r.website) };
  if (!s(e.linkedinLink?.primaryLinkUrl) && s(r.linkedin)) personBody.linkedinLink = { primaryLinkUrl: url(r.linkedin) };
  const a = (PF.address && e[PF.address]) || {};
  if (PF.address && !s(a.addressStreet1) && !s(a.addressCity) && Object.values(addr).some(Boolean)) personBody[PF.address] = addr;
  if (PF.tags) personBody[PF.tags.field] = [...new Set([...(e[PF.tags.field] || []), ...chosen])];
  if (PF.source && !s(e[PF.source.field])) personBody[PF.source.field] = PF.source.value;
  if (intro && !introKept) personBody[introKey] = intro.id;
  // Cards given add up over time (never removed): a second meeting may bring the other card.
  if (PF.cardsGiven && cards.length) personBody[PF.cardsGiven.field] = [...new Set([...(e[PF.cardsGiven.field] || []), ...cards])];
}
for (const k of Object.keys(personBody)) if (personBody[k] === undefined) delete personBody[k];

const today = $now.toFormat('d LLL yyyy');
// Twenty's note/task editor reads BlockNote JSON; markdown alone opens as a blank body.
const blocks = lines => JSON.stringify(lines.flatMap(l => l.split('\n')).map(text => ({
  id: ([1e7] + -1e3 + -4e3 + -8e3 + -1e11).replace(/[018]/g, c => (c ^ Math.random() * 16 >> c / 4).toString(16)),
  type: 'paragraph', props: { textColor: 'default', backgroundColor: 'default', textAlignment: 'left' },
  content: text ? [{ type: 'text', text, styles: {} }] : [], children: [] })));
// An existing record keeps its own name (empty boxes are filled only), so show that name.
const whoName = existing ? existing.name || {} : {};
const who = `${s(whoName.firstName) || s(r.firstName)} ${s(whoName.lastName) || s(r.lastName)}`.trim() || cname || 'contact';
// With no website/address field configured, those details are kept in the note instead.
const extra = [!PF.website && s(r.website) ? `Website: ${s(r.website)}` : '',
  !PF.address && Object.values(addr).some(Boolean) ? `Address: ${Object.values(addr).filter(Boolean).join(', ')}` : ''];
const gave = cardLabels.length ? `Gave them my ${cardLabels.length > 1 ? 'cards' : 'card'}: ${cardLabels.join(' and ')}.` : '';
const lines = [s(r.note), ...notLinks, ...extra, intro ? `Introduced by ${intro.name}.` : '', gave, `Added from a business card on ${today}.`].filter(Boolean);

// Follow-up: a task when there is a next step or a date; a calendar event only when there is a date.
const FU = FUJSON;
let follow = null;
if (FU) {
  const next = s(r.nextStep);
  const pick = [].concat(r.followUp ?? [])[0] || 'No reminder';
  const DAYS = { 'Tomorrow': 1, 'In 3 days': 3, 'In 1 week': 7, 'In 2 weeks': 14 };
  const picked = s(r.followDate).slice(0, 10);  // a typed date wins over the dropdown
  const date = /^\d{4}-\d{2}-\d{2}$/.test(picked) ? picked
    : DAYS[pick] ? $now.setZone(FU.timezone).plus({ days: DAYS[pick] }).toFormat('yyyy-MM-dd') : '';
  if (next || date) {
    const title = (`Follow up with ${who}` + (next ? `: ${next}` : '')).slice(0, 200);
    const tl = [next ? `Next step: ${next}` : '', form.metAt ? `Met at: ${s(form.metAt)}` : '',
                `Added from a business card on ${today}.`].filter(Boolean);
    follow = {
      title, next, date, metAt: s(form.metAt),
      when: date ? DateTime.fromISO(date, { zone: FU.timezone }).toFormat('ccc d LLL') : '',
      taskBody: { title, status: 'TODO', assigneeId: FU.assigneeMemberId,
        // 9:00 local on the due day, so Twenty lists it under that day.
        dueAt: date ? DateTime.fromISO(date, { zone: FU.timezone }).set({ hour: 9 }).toUTC().toISO() : null,
        bodyV2: { markdown: tl.join('\n\n'), blocknote: blocks(tl) } },
    };
  }
}
// Google Contacts copy (People API person); the Twenty link is added once the person is saved.
const contact = CONTACTS_ON && [].concat(r.addContact ?? []).includes('Yes') ? {
  body: {
    names: [{ givenName: s(r.firstName), familyName: s(r.lastName) }],
    ...(emails.length ? { emailAddresses: emails.map(value => ({ value })) } : {}),
    ...(phones.length ? { phoneNumbers: phones.map(p => ({ value: `${p.callingCode} ${p.number}` })) } : {}),
    ...(cname || s(r.jobTitle) ? { organizations: [{ name: cname, title: s(r.jobTitle) }] } : {}),
    urls: [...(s(r.website) ? [{ value: url(r.website), type: 'Website' }] : []),
           ...(s(r.linkedin) ? [{ value: url(r.linkedin), type: 'LinkedIn' }] : [])],
    ...(Object.values(addr).some(Boolean) ? { addresses: [{ streetAddress: addr.addressStreet1, city: addr.addressCity,
        region: addr.addressState, postalCode: addr.addressPostcode, country: addr.addressCountry }] } : {}),
    biographies: [{ value: [form.metAt ? `Met at ${s(form.metAt)}.` : '', `Added from a business card on ${today}.`]
      .filter(Boolean).join(' '), contentType: 'TEXT_PLAIN' }],
  },
} : null;
return [{ json: {
  mode, personId, personBody, createCompany, companyBody, companyId, contact, foundByEmail,
  companyName: match ? match.name : cname,
  noteTitle: form.metAt ? `Met at ${s(form.metAt)}` : `Business card - ${today}`,
  noteMarkdown: lines.join('\n\n'),
  noteBlocknote: blocks(lines),
  follow,
  keepCard: [].concat(form.keepCard ?? []).includes('Yes') && $('Build Claude request').isExecuted,
  who, cardLabels, introducer,
} }];
""".replace("PFJSON", json.dumps(PF)).replace("FUJSON", FU_JS).replace("CONTACTS_ON", "true" if GC else "false"))

if_true("New company?", "={{ $json.createCompany }}")
twenty("Create company", "POST", f"{TWENTY}/rest/companies",
       body_expr="={{ JSON.stringify($('Plan the save').first().json.companyBody) }}")
code("Add company to person", r"""
const plan = $('Plan the save').first().json;
const created = $('Create company').isExecuted ? Object.values($('Create company').first().json.data)[0] : null;
const companyId = created ? created.id : plan.companyId;
const body = { ...plan.personBody, ...(companyId ? { companyId } : {}) };
return [{ json: { ...plan, body, companyId, companyCreated: !!created } }];
""")
if_true("Existing person?", "={{ $json.mode === 'update' }}")
twenty("Update person", "PATCH", f"={TWENTY}/rest/people/{{{{ $json.personId }}}}",
       body_expr="={{ JSON.stringify($json.body) }}")
twenty("Create person", "POST", f"{TWENTY}/rest/people", body_expr="={{ JSON.stringify($json.body) }}")
code("Person saved", r"""
const plan = $('Add company to person').first().json;
const node = $('Update person').isExecuted ? 'Update person' : 'Create person';
const rec = Object.values($(node).first().json.data)[0];
return [{ json: { ...plan, personId: rec.id } }];
""")
if PRIMARY:
    if_true("Set primary contact?", "={{ $json.companyCreated }}")
    twenty("Set primary contact", "PATCH", f"={TWENTY}/rest/companies/{{{{ $json.companyId }}}}",
           body_expr="={{ JSON.stringify({ PRIMARYId: $json.personId }) }}".replace("PRIMARY", PRIMARY))
twenty("Create note", "POST", f"{TWENTY}/rest/notes", body_expr=(
    "={{ JSON.stringify({ title: $('Person saved').first().json.noteTitle, "
    "bodyV2: { markdown: $('Person saved').first().json.noteMarkdown, "
    "blocknote: $('Person saved').first().json.noteBlocknote } }) }}"))
twenty("Link note to person", "POST", f"{TWENTY}/rest/noteTargets", body_expr=(
    "={{ JSON.stringify({ noteId: Object.values($json.data)[0].id, "
    "targetPersonId: $('Person saved').first().json.personId }) }}"))

# ---------------------------------------------------------------- 5b. optional follow-up (task + calendar)
if FU:
    if_true("Follow-up?", "={{ !!$('Plan the save').first().json.follow }}")
    twenty("Create task", "POST", f"{TWENTY}/rest/tasks",
           body_expr="={{ JSON.stringify($('Plan the save').first().json.follow.taskBody) }}")
    code("Task links", r"""
// Link the task to the person and (if any) the company: one item per link.
const task = Object.values($('Create task').first().json.data)[0];
const p = $('Person saved').first().json;
return [{ json: { taskId: task.id, targetPersonId: p.personId } }]
  .concat(p.companyId ? [{ json: { taskId: task.id, targetCompanyId: p.companyId } }] : []);
""")
    twenty("Link task", "POST", f"{TWENTY}/rest/taskTargets", body_expr="={{ JSON.stringify($json) }}")
    code("Task saved", r"""
// One item again; builds the calendar event (no guests, so nobody is ever emailed).
const f = $('Plan the save').first().json.follow;
const p = $('Person saved').first().json;
const taskId = Object.values($('Create task').first().json.data)[0].id;
const next = new Date(Date.parse(f.date + 'T12:00:00Z') + 864e5).toISOString().slice(0, 10);
const description = [f.next, f.metAt ? `Met at: ${f.metAt}` : '',
  `Open the task in Twenty: TWENTY_UI/object/task/${taskId}`,
  `Open ${p.who} in Twenty: TWENTY_UI/object/person/${p.personId}`,
  '(Tick the task off in Twenty, not here. Deleting the task in Twenty removes this event.)'].filter(Boolean).join('\n\n');
return [{ json: { taskId, hasDate: !!f.date, event: f.date ? {
  summary: f.title, description, start: { date: f.date }, end: { date: next },
  transparency: 'transparent', reminders: { useDefault: true },
  extendedProperties: { private: { twentyTaskId: taskId, source: 'card-scan' } } } : null } }];
""".replace("TWENTY_UI", TWENTY_UI))
    if_true("On calendar?", "={{ $json.hasDate }}")
    node("Add to calendar", "n8n-nodes-base.httpRequest", 4.2, {
        "method": "POST",
        "url": f"https://www.googleapis.com/calendar/v3/calendars/{FU['calendarId']}/events",
        "authentication": "predefinedCredentialType", "nodeCredentialType": "googleCalendarOAuth2Api",
        "sendQuery": True, "queryParameters": {"parameters": [{"name": "sendUpdates", "value": "none"}]},
        "sendBody": True, "specifyBody": "json", "jsonBody": "={{ JSON.stringify($json.event) }}",
        "options": {"timeout": 30000, "response": {"response": {"neverError": True}}},
    }, credentials={"googleCalendarOAuth2Api": FU["googleCalendar"]}, onError="continueRegularOutput")
    if_true("Event made?", "={{ $json.kind === 'calendar#event' && !!$json.id }}")
    twenty("Save event id", "PATCH", f"={TWENTY}/rest/tasks/{{{{ $('Task saved').first().json.taskId }}}}",
           body_expr="={{ JSON.stringify({ calendarEventId: $('Add to calendar').first().json.id }) }}")

# ---------------------------------------------------------------- 5c. optional Google Contacts copy
if GC:
    CRED_GC = {"googleContactsOAuth2Api": GC["credential"]}

    def google_contacts(name, method, url, query=None, body_expr=None, **extra):
        p = {"method": method, "url": url, "authentication": "predefinedCredentialType",
             "nodeCredentialType": "googleContactsOAuth2Api",
             "options": {"timeout": 30000, "response": {"response": {"neverError": True}}}}
        if query:
            p["sendQuery"] = True
            p["queryParameters"] = {"parameters": [{"name": k, "value": v} for k, v in query]}
        if body_expr:
            p.update({"sendBody": True, "specifyBody": "json", "jsonBody": body_expr})
        return node(name, "n8n-nodes-base.httpRequest", 4.2, p, credentials=CRED_GC,
                    onError="continueRegularOutput", **extra)

    if_true("Phone contact?", "={{ !!$('Plan the save').first().json.contact }}")
    # Read the contact list itself (no search index: that lags minutes behind and ignores
    # phone formatting); up to 20 pages of 1,000 contacts.
    rd = google_contacts("Read Google contacts", "GET", "https://people.googleapis.com/v1/people/me/connections",
                         query=[("personFields", "emailAddresses,phoneNumbers"), ("pageSize", "1000")])
    next(n for n in nodes if n["name"] == rd)["parameters"]["options"]["pagination"] = {"pagination": {
        "paginationMode": "updateAParameterInEachRequest",
        "parameters": {"parameters": [{"type": "qs", "name": "pageToken", "value": "={{ $response.body.nextPageToken }}"}]},
        "paginationCompleteWhen": "other", "completeExpression": "={{ !$response.body.nextPageToken }}",
        "limitPagesFetched": True, "maxRequests": 20}}
    code("Contact plan", r"""
// Skip it when any of its emails or phones is already in Google Contacts; else add it, with a link to Twenty.
const c = $('Plan the save').first().json.contact;
const p = $('Person saved').first().json;
const pages = $('Read Google contacts').all().map(i => i.json);
const digits = v => String(v || '').replace(/\D/g, '').slice(-10);
const mine = new Set([...(c.body.emailAddresses || []).map(e => 'e:' + e.value.toLowerCase()),
  ...(c.body.phoneNumbers || []).map(n => digits(n.value)).filter(d => d.length >= 7).map(d => 'p:' + d)]);
const found = pages.some(pg => (pg.connections || []).some(x =>
  (x.emailAddresses || []).some(e => mine.has('e:' + String(e.value).toLowerCase())) ||
  (x.phoneNumbers || []).some(n => mine.has('p:' + digits(n.canonicalForm || n.value)))));
const res = { error: pages.find(pg => pg.error) };
const body = { ...c.body, urls: [...c.body.urls, { value: `TWENTY_UI/object/person/${p.personId}`, type: 'Twenty CRM' }] };
return [{ json: { found, searchFailed: !!res.error, body } }];
""".replace("TWENTY_UI", TWENTY_UI))
    if_true("New contact?", "={{ !$json.found && !$json.searchFailed }}")
    google_contacts("Add to Google Contacts", "POST", "https://people.googleapis.com/v1/people:createContact",
                    query=[("personFields", "names")], body_expr="={{ JSON.stringify($json.body) }}")

if_true("Keep card photo?", "={{ $('Person saved').first().json.keepCard }}")

# ---------------------------------------------------------------- 6. optional card photos (front, back)
code("Ready card file", r"""
// One item per kept photo; later steps pair items by index ($itemIndex).
const b = $('Build Claude request').first();
const p = $('Person saved').first().json;
return b.json.photos.map(ph => ({
  json: { size: ph.bytes, side: ph.side, mime: ph.mime, personId: p.personId,
          filename: `business-card-${ph.side}-${p.personId.slice(0, 8)}.${ph.mime === 'image/png' ? 'png' : 'jpg'}` },
  binary: { card: b.binary[ph.side] } }));
""")
twenty("Start upload", "POST", f"{TWENTY}/metadata", body_expr=(
    "={{ JSON.stringify({ query: 'mutation($filename: String!, $size: Float!, $fileFolder: FileFolder!, "
    "$fieldMetadataId: String) { createFileUpload(filename: $filename, size: $size, fileFolder: $fileFolder, "
    "fieldMetadataId: $fieldMetadataId) { fileId uploadUrl contentType } }', variables: { filename: $json.filename, "
    f"size: $json.size, fileFolder: 'FilesField', fieldMetadataId: '{ATTACHMENT_FILE_FIELD_ID}' }} }}) }}}}"))
code("Upload target", r"""
// Twenty hands back its public URL; n8n reaches the same path on its internal API URL.
const cards = $('Ready card file').all();
return $input.all().map((it, i) => {
  const t = it.json.data.createFileUpload;
  const path = String(t.uploadUrl).replace(/^https?:\/\/[^/]+/i, '');
  return { json: { ...cards[i].json, fileId: t.fileId, contentType: t.contentType, putUrl: 'TWENTY' + path },
           binary: cards[i].binary };
});
""".replace("TWENTY", TWENTY))
node("Send photo", "n8n-nodes-base.httpRequest", 4.2, {
    "method": "PUT", "url": "={{ $json.putUrl }}",
    "sendHeaders": True, "headerParameters": {"parameters": [{"name": "Content-Type", "value": "={{ $json.contentType }}"}]},
    "sendBody": True, "contentType": "binaryData", "inputDataFieldName": "card",
    "options": {"timeout": 60000},
})
twenty("Finish upload", "POST", f"{TWENTY}/metadata", body_expr=(
    "={{ JSON.stringify({ query: 'mutation($fileId: String!) { completeFileUpload(fileId: $fileId) { id } }', "
    "variables: { fileId: $('Upload target').all()[$itemIndex].json.fileId } }) }}"))
twenty("Attach to person", "POST", f"{TWENTY}/rest/attachments", body_expr=(
    "={{ JSON.stringify({ name: $('Upload target').all()[$itemIndex].json.filename, "
    "file: [{ fileId: $('Upload target').all()[$itemIndex].json.fileId, "
    "label: 'Business card (' + $('Upload target').all()[$itemIndex].json.side + ')' }], "
    "targetPersonId: $('Upload target').all()[$itemIndex].json.personId }) }}"))

# ---------------------------------------------------------------- 7. done page
ICON = {
    "person": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-8 8-8s8 3.6 8 8"/>',
    "company": '<path d="M4 21V5l8-2v18M12 9h8v12M7 9h2M7 13h2M15 13h2M15 17h2"/>',
    "note": '<path d="M6 3h9l4 4v14H6zM14 3v5h5M9 13h7M9 17h5"/>',
    "photo": '<rect x="3" y="6" width="18" height="13" rx="2"/><circle cx="12" cy="12.5" r="3.2"/>',
    "nophoto": '<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 6l18 13"/>',
    "task": '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    "intro": '<circle cx="8" cy="8" r="3.5"/><path d="M2 20c0-3.6 2.7-6.5 6-6.5s6 2.9 6 6.5M15 9h7M19 6l3 3-3 3"/>',
    "card": '<rect x="2.5" y="6" width="19" height="12" rx="2"/><path d="M6 10h6M6 14h9"/>',
    "contact": '<rect x="4" y="3" width="16" height="18" rx="2"/><circle cx="12" cy="10" r="3"/><path d="M7.5 17c.8-2 2.5-3 4.5-3s3.7 1 4.5 3"/>',
    "nocontact": '<rect x="4" y="3" width="16" height="18" rx="2"/><circle cx="12" cy="10" r="3"/><path d="M7.5 17c.8-2 2.5-3 4.5-3s3.7 1 4.5 3M4 3l16 18"/>',
    "nocal": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4M3 5l18 16"/>',
}
code("Saved summary", r"""
// Builds the custom Saved page: who was saved and exactly what happened.
const p = $('Person saved').first().json;
const plan = $('Plan the save').first().json;
const r = $('Review page').first().json;
const prep = $('Prepare review').first().json;
const form = $('Card scan form').first().json;
const ICON = ICONJSON;
const esc = v => String(v ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const icon = (k, muted) => `<svg viewBox="0 0 24 24" fill="none" stroke="${muted ? 'var(--cs-hint)' : 'currentColor'}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ICON[k]}</svg>`;
const s = v => (typeof v === 'string' ? v.trim() : '');
const did = [];
const PF = PFJSON;
const LABEL = { name: 'name', jobTitle: 'job title', emails: 'email', phones: 'phone', linkedinLink: 'LinkedIn',
                ...(PF.website ? { [PF.website]: 'website' } : {}), ...(PF.address ? { [PF.address]: 'address' } : {}) };
if (plan.mode === 'create') did.push(['person', `Created ${esc(p.who)}`, 'New person in Twenty']);
else {
  const filled = Object.keys(plan.personBody).map(k => LABEL[k]).filter(Boolean);
  if (plan.foundByEmail) did.push(['person', `Already in Twenty: updated ${esc(p.who)}`, 'Same email found; empty boxes filled only']);
  else did.push(['person', `Updated ${esc(p.who)}`, filled.length ? `Filled in: ${filled.join(', ')}` : (PF.tags ? `Nothing new to fill in; ${PF.tags.label} kept up to date` : 'Nothing new to fill in')]);
}
const cname = s(r.company);
if (p.companyCreated) did.push(['company', `Created ${esc(cname)}`, PRIMARY_ON ? 'New company, with this person as main contact' : 'New company in Twenty']);
else if (plan.companyId) did.push(['company', `Linked to ${esc(plan.companyName || cname)}`, 'Company already in Twenty']);
did.push(['note', 'Note added', esc(plan.noteTitle)]);
if (plan.introducer) did.push(plan.introducer.saved ? ['intro', `Introduced by ${esc(plan.introducer.name)}`, 'Saved on the person']
  : ['intro', `Introduced by ${esc(plan.introducer.name)}: in the note only`, 'Someone else is already saved as their introducer', true]);
if ((plan.cardLabels || []).length) did.push(['card', `Gave them your ${esc(plan.cardLabels.join(' and '))} card${plan.cardLabels.length > 1 ? 's' : ''}`, 'Saved on the person']);
const photos = $('Attach to person').isExecuted ? $('Attach to person').all().length : 0;
const taken = $('Build Claude request').isExecuted ? $('Build Claude request').first().json.photos.length : 0;
if (photos) did.push(['photo', `${photos === 2 ? 'Front and back photos' : 'Card photo'} attached`, 'On the Files tab']);
else if (taken) did.push(['nophoto', 'Card photos not kept', 'You chose No', true]);
const follow = plan.follow;
if (follow && $('Create task').isExecuted) {
  did.push(['task', 'Follow-up task added', follow.date ? `Due ${esc(follow.when)}, in your Twenty tasks` : 'No due date, in your Twenty tasks']);
  if ($('Save event id').isExecuted) did.push(['calendar', 'On your calendar', `All day ${esc(follow.when)}, marked free`]);
  else if (follow.date) did.push(['nocal', 'Calendar event not made yet', 'The task is saved; the event is retried every 5 minutes', true]);
}
if (plan.contact && $('Contact plan').isExecuted) {
  const cp = $('Contact plan').first().json;
  if (cp.found) did.push(['contact', 'Already in your phone contacts', 'Same email or phone found; nothing added']);
  else if ($('Add to Google Contacts').isExecuted && $('Add to Google Contacts').first().json.resourceName)
    did.push(['contact', 'Added to your phone contacts', 'Google Contacts; your phone syncs it']);
  else did.push(['nocontact', 'Not added to phone contacts', 'Google sign-in in n8n may need renewing', true]);
}
const initials = (s(r.firstName)[0] || '') + (s(r.lastName)[0] || '') || (cname[0] || '?');
const meta = [s(r.jobTitle), cname].filter(Boolean).map(esc).join(' &middot; ');
const pills = (PF.tags ? [].concat(form[PF.tags.field] || []) : []).map(v => `<span class="cs-pill">${esc(v)}</span>`).join('');
const html = `<main class="cs"><div class="cs-steps"></div>
<div class="cs-head"><div class="cs-tick"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></div>
<h1>Saved to Twenty</h1><p class="cs-sub">Here's exactly what changed.</p></div>
<div class="cs-card"><div class="cs-person"><div class="cs-avatar">${esc(initials.toUpperCase())}</div><div><div class="cs-name">${esc(p.who)}</div>${meta ? `<div class="cs-meta">${meta}</div>` : ''}${pills}</div></div></div>
<div class="cs-card"><p class="cs-q">What happened</p><ul class="cs-did">${did.map(([k, a, b, m]) => `<li>${icon(k, m)}<div>${a}<small>${b}</small></div></li>`).join('')}</ul></div>
<a class="cs-btn" href="TWENTY_UI/object/person/${p.personId}">Open in Twenty</a>
<a class="cs-btn cs-quiet" href="FORM_URL${prep.themeQ}">Scan another card</a></main>`;
// n8n ignores the CSS option on showText completion pages, so the style rides in the HTML.
return [{ json: { html: `<style>${prep.css.saved}</style>` + html } }];
""".replace("PRIMARY_ON", "true" if PRIMARY else "false").replace("ICONJSON", json.dumps(ICON)).replace("PFJSON", json.dumps(PF)).replace("TWENTY_UI", TWENTY_UI).replace("FORM_URL", FORM_URL))
node("Saved", "n8n-nodes-base.form", 2.5, {
    "operation": "completion", "respondWith": "showText",
    "limitWaitTime": True, "limitType": "afterTimeInterval", "resumeAmount": 10, "resumeUnit": "minutes",
    "responseText": "={{ $json.html }}",
}, webhookId=str(uuid.uuid5(uuid.NAMESPACE_URL, "card-scan/done")))

# ---------------------------------------------------------------- wiring
link("Card scan form", "Photo attached?")
link("Photo attached?", "Split photos", 0)
link("Split photos", "Shrink photo")
link("Photo attached?", "QR link?", 1)
link("QR link?", "Read the link", 0)
link("QR link?", "Tidy details", 1)
link("Read the link", "Ask Claude?")
link("Ask Claude?", "Claude reads card", 0)
link("Ask Claude?", "Tidy details", 1)
link("Shrink photo", "Build Claude request")
link("Build Claude request", "Claude reads card")
link("Claude reads card", "Tidy details")
link("Tidy details", "Find people")
link("Find people", "Find companies")
if PF["metThrough"]:
    link("Find companies", "Read everyone")
    link("Read everyone", "Prepare review")
else:
    link("Find companies", "Prepare review")
link("Prepare review", "Review page")
link("Review page", "Save?")
link("Save?", "Check again", 0)
link("Check again", "People by typed email")
link("People by typed email", "Companies by typed details")
link("Companies by typed details", "Plan the save")
link("Save?", "Nothing saved", 1)
link("Plan the save", "New company?")
link("New company?", "Create company", 0)
link("New company?", "Add company to person", 1)
link("Create company", "Add company to person")
link("Add company to person", "Existing person?")
link("Existing person?", "Update person", 0)
link("Existing person?", "Create person", 1)
link("Update person", "Person saved")
link("Create person", "Person saved")
if PRIMARY:
    link("Person saved", "Set primary contact?")
    link("Set primary contact?", "Set primary contact", 0)
    link("Set primary contact?", "Create note", 1)
    link("Set primary contact", "Create note")
else:
    link("Person saved", "Create note")
link("Create note", "Link note to person")
AFTER_NOTE = "Phone contact?" if GC else "Keep card photo?"
if FU:
    link("Link note to person", "Follow-up?")
    link("Follow-up?", "Create task", 0)
    link("Follow-up?", AFTER_NOTE, 1)
    link("Create task", "Task links")
    link("Task links", "Link task")
    link("Link task", "Task saved")
    link("Task saved", "On calendar?")
    link("On calendar?", "Add to calendar", 0)
    link("On calendar?", AFTER_NOTE, 1)
    link("Add to calendar", "Event made?")
    link("Event made?", "Save event id", 0)
    link("Event made?", AFTER_NOTE, 1)
    link("Save event id", AFTER_NOTE)
else:
    link("Link note to person", AFTER_NOTE)
if GC:
    link("Phone contact?", "Read Google contacts", 0)
    link("Phone contact?", "Keep card photo?", 1)
    link("Read Google contacts", "Contact plan")
    link("Contact plan", "New contact?")
    link("New contact?", "Add to Google Contacts", 0)
    link("New contact?", "Keep card photo?", 1)
    link("Add to Google Contacts", "Keep card photo?")
link("Keep card photo?", "Ready card file", 0)
link("Keep card photo?", "Saved summary", 1)
link("Ready card file", "Start upload")
link("Start upload", "Upload target")
link("Upload target", "Send photo")
link("Send photo", "Finish upload")
link("Finish upload", "Attach to person")
link("Attach to person", "Saved summary")
link("Saved summary", "Saved")

workflow = {
    "name": "Card scan \u2192 Twenty",
    "nodes": nodes,
    "connections": connections,
    "settings": {
        "executionOrder": "v1",
        # Successful runs hold card photos + contact details; keep them only while testing.
        "saveDataSuccessExecution": "all" if CFG.get("saveSuccessfulRuns") else "none",
        "saveDataErrorExecution": "all",
        "saveManualExecutions": False,
        "callerPolicy": "workflowsFromSameOwner",
        # Optional n8n error workflow to run when this one fails; empty = none.
        **({"errorWorkflow": CFG["errorWorkflowId"]} if CFG.get("errorWorkflowId") else {}),
    },
}
out = HERE / "card-scan.workflow.json"
out.write_text(json.dumps(workflow, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"wrote {out} ({len(nodes)} nodes)")
