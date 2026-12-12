"""Builds the n8n follow-up jobs that go with the card-scan page.

1. "Follow-ups: morning push" - 8:30 every morning, counts open Twenty tasks due today or overdue;
   if there are any, one ntfy push with the COUNT only (no names: ntfy.sh is a public relay).
   Tapping it opens Twenty's task list.
2. "Follow-ups: calendar sync" - every 5 minutes, looks for Twenty tasks that have a calendar
   event (Calendar event ID set) and were edited or deleted since the last look:
   edited -> the event's title, notes and date follow; deleted -> the event is deleted.
   Marking a task Done changes nothing visible, so its event stays as a record of the contact.
   A deleted event in Calendar never touches the task. Restoring a task does not bring its event back.
   It also gives an event to any task made in Twenty itself that has a due date (created after
   followUp.eventsForTasksSince), and to a card-scan task whose event failed.

Settings come from config.json next to this file (followUp + credentials). Output:
followup-morning-push.workflow.json and followup-calendar-sync.workflow.json next to this file
(hold no keys; credentials are referenced by n8n id/name only).
Run:  python build_followup_jobs.py
"""
import json
import pathlib
import uuid

HERE = pathlib.Path(__file__).parent
_cfg_file = HERE / "config.json"
if not _cfg_file.exists():
    _cfg_file = HERE / "config.example.json"
    print("config.json not found: building with config.example.json")
CFG = json.loads(_cfg_file.read_text(encoding="utf-8"))
TWENTY = CFG["twentyApiUrl"].rstrip("/")
TWENTY_UI = CFG["twentyUiUrl"].rstrip("/")
CRED_TWENTY = {"httpHeaderAuth": CFG["credentials"]["twenty"]}
FU = CFG["followUp"]
TZ = FU["timezone"]
NTFY = FU["ntfyTopicUrl"]  # e.g. https://ntfy.sh/<your-topic>
CRED_GOOGLE = {"googleCalendarOAuth2Api": FU["googleCalendar"]}
CAL = FU["calendarId"]


def builder(prefix):
    nodes, connections, x = [], {}, [0]

    def node(name, ntype, version, params, **extra):
        x[0] += 220
        n = {"id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"{prefix}/{name}")), "name": name,
             "type": ntype, "typeVersion": version, "position": [x[0], 300], "parameters": params}
        n.update(extra)
        nodes.append(n)
        return name

    def link(src, dst, out=0):
        outs = connections.setdefault(src, {"main": []})["main"]
        while len(outs) <= out:
            outs.append([])
        outs[out].append({"node": dst, "type": "main", "index": 0})

    return nodes, connections, node, link


SETTINGS = {
    "executionOrder": "v1",
    "saveDataSuccessExecution": "none",   # runs only hold a count; nothing worth keeping
    "saveDataErrorExecution": "all",
    "saveManualExecutions": False,
    "timezone": TZ,
    "callerPolicy": "workflowsFromSameOwner",
    # Optional n8n error workflow to run when a job fails; empty = none.
    **({"errorWorkflow": CFG["errorWorkflowId"]} if CFG.get("errorWorkflowId") else {}),
}

# ---------------------------------------------------------------- morning push
nodes, connections, node, link = builder("followup-push")
node("Every morning 8:30", "n8n-nodes-base.scheduleTrigger", 1.2, {
    "rule": {"interval": [{"field": "cronExpression", "expression": "30 8 * * *"}]}})
node("Open tasks due", "n8n-nodes-base.httpRequest", 4.2, {
    "method": "GET", "url": f"{TWENTY}/rest/tasks",
    "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
    "sendQuery": True, "queryParameters": {"parameters": [
        # due by the end of today (local), and not Done (an empty status counts as open)
        {"name": "filter", "value": "={{ 'and(dueAt[lte]:\"' + $now.setZone('" + TZ + "').endOf('day').toUTC().toISO()"
                                    " + '\",or(status[is]:NULL,status[neq]:DONE))' }}"},
        {"name": "limit", "value": "1"}]},
    "options": {"timeout": 30000},
}, credentials=CRED_TWENTY)
node("Anything due?", "n8n-nodes-base.if", 2.2, {
    "conditions": {
        "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
        "conditions": [{"id": str(uuid.uuid5(uuid.NAMESPACE_URL, "followup-push/due")),
                        "leftValue": "={{ Number($json.totalCount ?? 0) }}", "rightValue": 0,
                        "operator": {"type": "number", "operation": "gt"}}],
        "combinator": "and"},
    "looseTypeValidation": True, "options": {}})
node("Push the count", "n8n-nodes-base.httpRequest", 4.2, {
    "method": "POST", "url": NTFY,
    "sendHeaders": True, "headerParameters": {"parameters": [
        {"name": "Title", "value": "Follow-ups today"},
        {"name": "Tags", "value": "calendar"},
        {"name": "Click", "value": f"{TWENTY_UI}/objects/tasks"}]},
    "sendBody": True, "contentType": "raw", "rawContentType": "text/plain",
    # Count only: no names or details pass through the public relay.
    "body": "={{ (n => `You have ${n} follow-up${n === 1 ? '' : 's'} due or overdue. Tap to open your tasks in Twenty.`)(Number($('Open tasks due').first().json.totalCount)) }}",
    "options": {"timeout": 30000},
})
link("Every morning 8:30", "Open tasks due")
link("Open tasks due", "Anything due?")
link("Anything due?", "Push the count", 0)

out = HERE / "followup-morning-push.workflow.json"
out.write_text(json.dumps({"name": "Follow-ups: morning push", "nodes": nodes, "connections": connections,
                           "settings": SETTINGS}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"wrote {out} ({len(nodes)} nodes)")

# ---------------------------------------------------------------- calendar sync (every 5 minutes)
nodes, connections, node, link = builder("followup-sync")
node("Every 5 minutes", "n8n-nodes-base.scheduleTrigger", 1.2, {
    "rule": {"interval": [{"field": "minutes", "minutesInterval": 5}]}})
node("Window", "n8n-nodes-base.code", 2, {"jsCode": r"""
// Look back to the last good run (2 minutes of overlap), or 10 minutes on the first run.
const st = $getWorkflowStaticData('global');
const until = $now.toUTC();
const last = st.lastGood ? DateTime.fromISO(st.lastGood) : until.minus({ minutes: 10 });
return [{ json: { since: last.minus({ minutes: 2 }).toISO(), until: until.toISO() } }];
""".strip()})


def tasks_query(name, filter_expr):
    return node(name, "n8n-nodes-base.httpRequest", 4.2, {
        "method": "GET", "url": f"{TWENTY}/rest/tasks",
        "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
        "sendQuery": True, "queryParameters": {"parameters": [
            {"name": "filter", "value": filter_expr},
            {"name": "depth", "value": "1"}, {"name": "limit", "value": "60"}]},
        "options": {"timeout": 30000},
    }, credentials=CRED_TWENTY, executeOnce=True)  # one run per poll, even when a query returns nothing


SINCE = "' + $('Window').first().json.since + '"
tasks_query("Edited tasks", "={{ 'and(calendarEventId[is]:NOT_NULL,updatedAt[gte]:\"" + SINCE + "\")' }}")
tasks_query("Deleted tasks", "={{ 'and(calendarEventId[is]:NOT_NULL,deletedAt[gte]:\"" + SINCE + "\")' }}")
# Tasks made in Twenty itself: a due date, no event yet,
# created after the cut-off. No time window, so a failed create is simply tried again next run. Tasks
# younger than 2 minutes wait one run, so the card-scan page can save its own event id first.
tasks_query("New dated tasks", "={{ 'and(calendarEventId[is]:NULL,dueAt[is]:NOT_NULL,createdAt[gte]:\"" +
            FU["eventsForTasksSince"] + "\",createdAt[lte]:\"' + $now.toUTC().minus({ minutes: 2 }).toISO() + '\")' }}")
node("Plan calendar changes", "n8n-nodes-base.code", 2, {"jsCode": r"""
// One item per calendar change: DELETE trashed, PATCH edited, POST (create) new dated tasks.
const tasks = n => (($(n).first().json.data || {}).tasks || []);
const edited = tasks('Edited tasks'), gone = tasks('Deleted tasks'), fresh = tasks('New dated tasks');
const describe = t => {
  const person = (t.taskTargets || []).map(x => x.targetPersonId).find(Boolean);
  return [(t.bodyV2 && t.bodyV2.markdown || '').trim(),
    `Open the task in Twenty: TWENTY_UI/object/task/${t.id}`,
    person ? `Open the person in Twenty: TWENTY_UI/object/person/${person}` : '',
    '(Tick the task off in Twenty, not here. Deleting the task in Twenty removes this event.)']
    .filter(Boolean).join('\n\n');
};
const dates = t => {
  const d = DateTime.fromISO(t.dueAt).setZone('TZ');
  return { start: { date: d.toFormat('yyyy-MM-dd') }, end: { date: d.plus({ days: 1 }).toFormat('yyyy-MM-dd') } };
};
const out = [];
for (const t of gone) out.push({ json: { method: 'DELETE', eventId: t.calendarEventId, taskId: t.id } });
for (const t of edited) {
  if (gone.some(g => g.id === t.id)) continue;
  const body = { summary: t.title || 'Follow-up', description: describe(t), ...(t.dueAt ? dates(t) : {}) };
  out.push({ json: { method: 'PATCH', eventId: t.calendarEventId, taskId: t.id, body } });
}
for (const t of fresh) {
  // The event id is the task id (hex is valid for Google), so a retried create cannot make a second
  // event: Google answers 409 "already exists" instead.
  const eventId = t.id.replace(/-/g, '');
  out.push({ json: { method: 'POST', create: true, eventId, taskId: t.id, body: {
    id: eventId, summary: t.title || 'Task', description: describe(t), ...dates(t),
    transparency: 'transparent', reminders: { useDefault: true },
    extendedProperties: { private: { twentyTaskId: t.id, source: 'twenty-task' } } } } });
}
// Nothing to do: this run is complete, so move the window on now.
if (!out.length) $getWorkflowStaticData('global').lastGood = $('Window').first().json.until;
return out;
""".replace("TWENTY_UI", TWENTY_UI).replace("TZ", TZ).strip()})
node("Update calendar", "n8n-nodes-base.httpRequest", 4.2, {
    "method": "={{ $json.method }}",
    "url": f"=https://www.googleapis.com/calendar/v3/calendars/{CAL}/events{{{{ $json.create ? '' : '/' + encodeURIComponent($json.eventId) }}}}",
    "authentication": "predefinedCredentialType", "nodeCredentialType": "googleCalendarOAuth2Api",
    "sendQuery": True, "queryParameters": {"parameters": [{"name": "sendUpdates", "value": "none"}]},
    # Always send a body (a toggle set by expression is ignored); DELETE ignores the empty {}.
    "sendBody": True, "specifyBody": "json",
    "jsonBody": "={{ JSON.stringify($json.body || {}) }}",
    "options": {"timeout": 30000, "response": {"response": {"fullResponse": True, "neverError": True}}},
}, credentials=CRED_GOOGLE)
node("Check results", "n8n-nodes-base.code", 2, {"jsCode": r"""
// Fine: an event already gone (404/410) for edits/deletes; created or already there (409) for creates.
// Anything else fails the run, the window does not move, and the next run tries again.
const plan = $('Plan calendar changes').all();
const res = $input.all().map((it, i) => ({ code: Number(it.json.statusCode), ...plan[i].json }));
const ok = r => r.create ? [200, 409].includes(r.code) : [200, 204, 404, 410].includes(r.code);
const bad = res.filter(r => !ok(r));
if (bad.length) throw new Error(`Calendar update failed for ${bad.length} task(s): ` +
  bad.map(b => `${b.method} task ${b.taskId} -> ${b.code}`).join('; '));
$getWorkflowStaticData('global').lastGood = $('Window').first().json.until;
// New events: their ids go back on the tasks next.
return res.filter(r => r.create).map(r => ({ json: { taskId: r.taskId, eventId: r.eventId } }));
""".strip()})
node("Save event ids", "n8n-nodes-base.httpRequest", 4.2, {
    "method": "PATCH", "url": f"={TWENTY}/rest/tasks/{{{{ $json.taskId }}}}",
    "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
    "sendBody": True, "specifyBody": "json",
    "jsonBody": "={{ JSON.stringify({ calendarEventId: $json.eventId }) }}",
    "options": {"timeout": 30000},
}, credentials=CRED_TWENTY)
link("Every 5 minutes", "Window")
link("Window", "Edited tasks")
link("Edited tasks", "Deleted tasks")
link("Deleted tasks", "New dated tasks")
link("New dated tasks", "Plan calendar changes")
link("Plan calendar changes", "Update calendar")
link("Update calendar", "Check results")
link("Check results", "Save event ids")

out = HERE / "followup-calendar-sync.workflow.json"
out.write_text(json.dumps({"name": "Follow-ups: calendar sync", "nodes": nodes, "connections": connections,
                           "settings": SETTINGS}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"wrote {out} ({len(nodes)} nodes)")
