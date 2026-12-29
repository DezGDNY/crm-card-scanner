// Who has gone quiet, and the tasks made for them. Pure functions: read lists, change nothing.
// Last contact = newest note on the person, or a finished task about them; with neither, the day they were added.
// Never picked: the ids in o.leaveOut, anyone with an open task, and for o.everyDays days anyone whose keep-in-touch task was deleted ("not now").
// Picks: longest quiet first, never more than o.perDay keep-in-touch tasks open at once.
const KIT_TITLE = 'Keep in touch: ';
function keepInTouch(d, now, o) {
  const firm = new Map(d.companies.map(c => [c.id, c.name])), last = {}, busy = new Set(), skipped = {}, leaveOut = new Set(o.leaveOut || []);
  const seen = (id, when, how) => { const t = Date.parse(when); if (id && t && !(last[id] && last[id].t >= t)) last[id] = { t, how }; };
  const isKit = t => String(t.title || '').startsWith(KIT_TITLE);
  // Our tasks also carry the person in their text, so one whose link to the person was never saved is still recognised.
  const written = t => isKit(t) ? (/\/object\/person\/([0-9a-f-]+)/i.exec((t.bodyV2 && t.bodyV2.markdown) || '') || [])[1] : '';
  const about = {};
  d.taskTargets.forEach(x => { if (x.targetPersonId) (about[x.taskId] = about[x.taskId] || new Set()).add(x.targetPersonId); });
  const persons = t => [...new Set([...(about[t.id] || []), written(t)])].filter(Boolean);
  d.noteTargets.forEach(x => seen(x.targetPersonId, x.createdAt, 'note'));
  d.tasks.forEach(t => persons(t).forEach(id => t.status === 'DONE' ? seen(id, t.updatedAt, 'finished task') : busy.add(id)));
  d.deletedTasks.filter(isKit).forEach(t => persons(t).forEach(id => {
    if (t.status === 'DONE') return seen(id, t.deletedAt, 'finished task');
    const back = Date.parse(t.deletedAt) + o.everyDays * 864e5;
    if (back > now && !(skipped[id] > back)) skipped[id] = back;
  }));
  const quiet = d.people.filter(p => !leaveOut.has(p.id)).map(p => {
    const n = p.name || {}, l = last[p.id] || { t: Date.parse(p.createdAt), how: '' };
    return { id: p.id, t: l.t, how: l.how, days: Math.floor((now - l.t) / 864e5), detail: [p.jobTitle, firm.get(p.companyId)].filter(Boolean).join(', '),
      label: [n.firstName, n.lastName].filter(Boolean).join(' ') || (p.emails || {}).primaryEmail || '(no name)', back: skipped[p.id] || 0 };
  }).filter(p => p.days >= o.quietDays).sort((a, b) => a.t - b.t || (a.id < b.id ? -1 : 1));
  const next = quiet.filter(p => !busy.has(p.id) && !p.back);
  const open = d.tasks.filter(t => isKit(t) && t.status !== 'DONE').length;
  return { picks: next.slice(0, Math.max(0, o.perDay - open)), next, inTasks: quiet.filter(p => busy.has(p.id)), skipped: quiet.filter(p => !busy.has(p.id) && p.back) };
}

const contactLine = (p, tz) => { const day = new Date(p.t).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: tz });
  return p.how ? `Last contact ${day} (${p.how}), ${p.days} days ago` : `No contact written down since you added them on ${day}`; };

// The task for one person. No due date: a dated task would also become a Google Calendar event.
function kitTask(p, o, twentyUi, tz, assigneeId) {
  const lines = [p.detail, contactLine(p, tz) + '.', `After you talk, set this task to Done. That keeps them off the list for ${o.quietDays} days.`,
    `Not now? Delete this task. They can come back after ${o.everyDays} days.`, `Open the person in Twenty: ${twentyUi}/object/person/${p.id}`].filter(Boolean);
  // Twenty's editor reads BlockNote JSON; markdown alone opens as a blank body (same shape as the card scan's tasks).
  const uid = () => 'xxxxxxxx-xxxx-4xxx-8xxx-xxxxxxxxxxxx'.replace(/x/g, () => Math.floor(Math.random() * 16).toString(16));
  const blocknote = JSON.stringify(lines.map(text => ({ id: uid(), type: 'paragraph', props: { textColor: 'default', backgroundColor: 'default', textAlignment: 'left' },
    content: [{ type: 'text', text, styles: {} }], children: [] })));
  return { title: KIT_TITLE + p.label, status: 'TODO', assigneeId, bodyV2: { markdown: lines.join('\n\n'), blocknote } };
}

// The words on the phone: counts only, never names (the push may pass through a public relay).
function morningText(due, made) {
  const lines = [due && `${due} follow-up${due === 1 ? '' : 's'} due or overdue.`, made && `${made} ${made === 1 ? 'person' : 'people'} to contact today.`].filter(Boolean);
  return { title: due ? 'Follow-ups today' : 'Keep in touch', body: lines.join('\n') + ' Tap to open your tasks in Twenty.' };
}

// The private page. Names come from cards and emails, so everything is escaped.
// Inside a Twenty dashboard (a sandboxed frame) a plain click would open Twenty in a tab that inherits the sandbox: blank, no sign-in.
// Ctrl/Cmd+click and the browser's own "open in new tab" are fine, so there the page says so and stops plain clicks.
function keepInTouchPage(r, twentyUi, days, tz) {
  const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
  const date = t => new Date(t).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: tz });
  const row = p => `<a href="${esc(twentyUi)}/object/person/${encodeURIComponent(p.id)}" target="_blank" rel="noopener"><b>${esc(p.label)}</b>${p.detail ? `<span>${esc(p.detail)}</span>` : ''}`
    + `<span>${contactLine(p, tz)}</span>${p.back ? `<span>Back on ${date(p.back)}</span>` : ''}</a>`;
  const block = (h, l) => l.length ? `<h2>${h}</h2><section>${l.map(row).join('')}</section>` : '';
  const n = r.next.length + r.inTasks.length + r.skipped.length;
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Keep in touch</title><style>
:root{color-scheme:light dark;--g:#F6EFE7;--c:#fff;--l:#E4D6C8;--i:#2A2420;--h:#5E5249;--a:#B53D17}
@media(prefers-color-scheme:dark){:root{--g:#1A1512;--c:#26201C;--l:#4A3F38;--i:#F4ECE3;--h:#D2C6BA;--a:#FF9A78}}
body{margin:0;background:var(--g);color:var(--i);font:16px/1.45 Nunito,system-ui,sans-serif}main{max-width:430px;margin:auto;padding:18px 16px 32px}
h1{font-size:28px;line-height:1.15;margin:0 0 6px}h2{font-size:18px;margin:18px 0 8px}p{margin:0 0 14px;color:var(--h)}section{background:var(--c);border:1px solid var(--l);border-radius:16px;padding:2px 14px;margin:0 0 14px}
a{display:block;padding:12px 0;color:var(--a);overflow-wrap:anywhere;text-decoration:none}a+a{border-top:1px solid var(--l)}a b{text-decoration:underline}span{display:block;color:var(--h);font-size:14px}
#tip{display:none;background:#FFF4E0;color:#2A2420;border:1px solid #F0D9A8;border-radius:12px;padding:10px 14px}.in #tip{display:block}.in #tip.now{outline:3px solid var(--a)}
</style></head><body><main><h1>Keep in touch</h1>
<p id="tip" role="status">To open a person: hold <b>Ctrl</b> and click the name. On a phone, press and hold it, then open it in a new tab.</p>
<p>${n ? `${n} ${n === 1 ? 'person' : 'people'} you haven't contacted in ${days} days.` : `Nobody has been quiet for ${days} days.`}</p>
${block('On your Tasks page now', r.inTasks)}${block('Next in line', r.next)}${block('Skipped for now (you deleted the task)', r.skipped)}
${n ? `<p>After you talk, set the task to Done or add a note to the person in Twenty. That takes them off this list for ${days} days.</p>` : ''}<p>Emails and meetings are not counted yet, only notes and finished tasks.</p></main>
<script>if(self!==top){document.documentElement.className='in';addEventListener('click',e=>{if(e.target.closest('a')&&!e.ctrlKey&&!e.metaKey){e.preventDefault();const t=document.getElementById('tip');t.className='now';t.scrollIntoView({block:'nearest'})}})}</script></body></html>`;
}
