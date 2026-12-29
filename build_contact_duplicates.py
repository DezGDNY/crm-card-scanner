"""Builds the n8n workflow "Contacts: weekly duplicates".

Monday 8:45: reads every person and company in Twenty, looks for likely duplicates (find_duplicates.js) and, if there
are any, sends ONE push with the COUNT only (no names: the push may pass through a public relay). Tapping it opens a page
on n8n that checks again and lists them, each with a link to the record in Twenty.
Reads only: you merge in Twenty (record page -> Merge with Another).

NOT_DUPLICATES: pairs you know are different, as ("id-1", "id-2"); they are never listed again.
Settings and credential ids come from config.json. Output: contact-duplicates.workflow.json (holds no keys).
Test:   node test_find_duplicates.js
Build:  python build_contact_duplicates.py
"""
import json
import pathlib
import uuid

NOT_DUPLICATES = []

HERE = pathlib.Path(__file__).parent
_cfg_file = HERE / "config.json"
if not _cfg_file.exists():
    _cfg_file = HERE / "config.example.json"
    print("config.json not found: building with config.example.json")
CFG = json.loads(_cfg_file.read_text(encoding="utf-8"))
TWENTY, TWENTY_UI = CFG["twentyApiUrl"].rstrip("/"), CFG["twentyUiUrl"].rstrip("/")
BASE = CFG["formUrl"].split("/form/")[0]
FU = CFG.get("followUp") or exit("config.json needs a followUp section (timezone and ntfyTopicUrl) for the duplicate list")
TZ = FU["timezone"]
NTFY_LOGIN = CFG["credentials"].get("ntfy")  # only if your topic needs a login
JS = (HERE / "find_duplicates.js").read_text(encoding="utf-8")
nodes, connections = [], {}


def node(name, ntype, version, params, x, y=300, **extra):
    nodes.append({"id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"contact-duplicates/{name}")), "name": name, "type": f"n8n-nodes-base.{ntype}",
                  "typeVersion": version, "position": [x, y], "parameters": params, **extra})


def link(src, dst, out=0):
    outs = connections.setdefault(src, {"main": []})["main"]
    while len(outs) <= out:
        outs.append([])
    outs[out].append({"node": dst, "type": "main", "index": 0})


def read(what, x):
    """Every record, 60 per call (Twenty's page size), following the cursor."""
    node(f"Read {what}", "httpRequest", 4.2, {
        "method": "GET", "url": f"{TWENTY}/rest/{what}", "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
        "sendQuery": True, "queryParameters": {"parameters": [{"name": "limit", "value": "60"}, {"name": "depth", "value": "0"}]},
        "options": {"timeout": 30000, "pagination": {"pagination": {
            "paginationMode": "updateAParameterInEachRequest",
            "parameters": {"parameters": [{"type": "qs", "name": "starting_after", "value": "={{ $response.body.pageInfo.endCursor }}"}]},
            "paginationCompleteWhen": "other", "completeExpression": "={{ !$response.body.pageInfo.hasNextPage }}",
            "limitPagesFetched": True, "maxRequests": 200}}},
    }, x, credentials={"httpHeaderAuth": CFG["credentials"]["twenty"]}, executeOnce=True)


def is_true(name, expr, x):
    node(name, "if", 2.2, {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
         "conditions": [{"id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"contact-duplicates/if/{name}")), "leftValue": expr, "rightValue": "",
                         "operator": {"type": "boolean", "operation": "true", "singleValue": True}}], "combinator": "and"},
         "looseTypeValidation": True, "options": {}}, x)


node("Monday 8:45", "scheduleTrigger", 1.2, {"rule": {"interval": [{"field": "cronExpression", "expression": "45 8 * * 1"}]}}, 0, 200)
node("Page opened", "webhook", 2, {"httpMethod": "GET", "path": "contact-duplicates", "responseMode": "responseNode", "options": {}}, 0, 400,
     webhookId=str(uuid.uuid5(uuid.NAMESPACE_URL, "contact-duplicates/webhook")))
read("people", 220)
read("companies", 440)
node("Find duplicates", "code", 2, {"jsCode": JS + f"""
const all = (node, key) => $(node).all().flatMap(i => ((i.json.data || {{}})[key]) || []);
const people = all('Read people', 'people'), companies = all('Read companies', 'companies');
const total = n => Number($(n).first().json.totalCount);
// A short read would look like "no duplicates", so it is an error instead.
if (people.length !== total('Read people') || companies.length !== total('Read companies')) throw new Error('Twenty returned fewer records than it counts');
const groups = findDuplicates(people, companies, {json.dumps(NOT_DUPLICATES)});
const isPage = $('Page opened').isExecuted;
return [{{ json: {{ isPage, count: groups.length, html: isPage ? duplicatesPage(groups, '{TWENTY_UI}', `${{people.length}} people, ${{companies.length}} companies`) : '' }} }}];
"""}, 660)
is_true("For the page?", "={{ $json.isPage }}", 880)
node("Show page", "respondToWebhook", 1.1, {"respondWith": "text", "responseBody": "={{ $json.html }}", "options": {"responseHeaders": {"entries": [
    {"name": "Content-Type", "value": "text/html; charset=utf-8"}, {"name": "Cache-Control", "value": "no-store"}]}}}, 1100, 400)
is_true("Any found?", "={{ $json.count > 0 }}", 1100)
nodes[-1]["position"][1] = 200
node("Push the count", "httpRequest", 4.2, {
    "method": "POST", "url": FU["ntfyTopicUrl"], **({"authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth"} if NTFY_LOGIN else {}),
    "sendHeaders": True, "headerParameters": {"parameters": [{"name": "Title", "value": "Possible duplicate contacts"}, {"name": "Tags", "value": "busts_in_silhouette"},
                                                             {"name": "Click", "value": f"{BASE}/webhook/contact-duplicates"}]},
    "sendBody": True, "contentType": "raw", "rawContentType": "text/plain",
    "body": "={{ `${$json.count} possible duplicate${$json.count === 1 ? '' : 's'} in Twenty. Tap to see the list.` }}", "options": {"timeout": 30000},
}, 1320, 200, **({"credentials": {"httpHeaderAuth": NTFY_LOGIN}} if NTFY_LOGIN else {}))
for a, b, o in (("Monday 8:45", "Read people", 0), ("Page opened", "Read people", 0), ("Read people", "Read companies", 0), ("Read companies", "Find duplicates", 0),
                ("Find duplicates", "For the page?", 0), ("For the page?", "Show page", 0), ("For the page?", "Any found?", 1), ("Any found?", "Push the count", 0)):
    link(a, b, o)

out = HERE / "contact-duplicates.workflow.json"
out.write_text(json.dumps({"name": "Contacts: weekly duplicates", "nodes": nodes, "connections": connections, "settings": {
    "executionOrder": "v1", "saveDataSuccessExecution": "none", "saveDataErrorExecution": "all", "saveManualExecutions": False, "timezone": TZ,
    "callerPolicy": "workflowsFromSameOwner", **({"errorWorkflow": CFG["errorWorkflowId"]} if CFG.get("errorWorkflowId") else {})}}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print(f"wrote {out.name} ({len(nodes)} nodes)")
