// Likely duplicate people and companies in Twenty. Pure function: reads two lists, changes nothing.
// people:    same email · same phone and a first or last name in common · same full name at the same company (or one has no company)
// companies: same web domain · same name once "Inc", "LLC", punctuation etc. are ignored
// ignore:    groups you know are NOT duplicates, as ["id-1", "id-2"] pairs
function findDuplicates(people, companies, ignore) {
  const norm = s => String(s || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/&/g, ' and ').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  const skip = new Set((ignore || []).map(p => [...p].sort().join('|')));
  const list = v => Array.isArray(v) ? v : [];
  const firmName = s => norm(s).replace(/^the /, '').replace(/( (inc|llc|ltd|limited|corp|corporation|co|company|plc|lp|llp|pllc))+$/, '');
  const host = l => String((l && l.primaryLinkUrl) || '').toLowerCase().replace(/^[a-z]+:\/\//, '').replace(/^www\./, '').split(/[/?#:]/)[0];
  const digits = (n, code) => { const d = String(n || '').replace(/\D/g, ''); return d.length >= 10 ? d.slice(-10) : d.length >= 7 ? String(code || '').replace(/\D/g, '') + d : ''; };
  const firm = new Map(companies.map(c => [c.id, c.name]));

  const P = people.map(p => {
    const n = p.name || {}, e = p.emails || {}, t = p.phones || {};
    return { id: p.id, label: [n.firstName, n.lastName].filter(Boolean).join(' ') || e.primaryEmail || '(no name)', detail: firm.get(p.companyId) || '', companyId: p.companyId || '',
      first: norm(n.firstName), last: norm(n.lastName),
      emails: [e.primaryEmail, ...list(e.additionalEmails)].map(x => String(x || '').trim().toLowerCase()).filter(Boolean),
      phones: [digits(t.primaryPhoneNumber, t.primaryPhoneCallingCode), ...list(t.additionalPhones).map(x => digits(x.number, x.callingCode))].filter(Boolean) };
  });
  const C = companies.map(c => ({ id: c.id, label: c.name || '(no name)', detail: host(c.domainName), name: firmName(c.name), host: host(c.domainName) }));
  const share = (a, b) => a.some(x => b.includes(x));
  const samePerson = (a, b) => {
    const why = [], both = a.first && a.last && a.first === b.first && a.last === b.last;
    if (share(a.emails, b.emails)) why.push('same email');
    if (share(a.phones, b.phones) && ((a.first && a.first === b.first) || (a.last && a.last === b.last))) why.push('same phone');  // name too: colleagues share an office line
    if (both && a.companyId && a.companyId === b.companyId) why.push('same name and company');
    else if (both && (!a.companyId || !b.companyId)) why.push('same name');
    return why;
  };
  const sameFirm = (a, b) => [a.host && a.host === b.host && 'same website', a.name && a.name === b.name && 'same name'].filter(Boolean);

  const groups = (items, same, kind) => {
    const top = items.map((_, i) => i), root = i => { while (top[i] !== i) i = top[i]; return i; }, why = {};
    items.forEach((a, i) => items.slice(i + 1).forEach((b, k) => {
      const r = same(a, b), j = i + 1 + k;
      if (!r.length || skip.has([a.id, b.id].sort().join('|'))) return;
      const x = root(i), y = root(j);
      if (x !== y) { top[y] = x; why[x] = new Set([...(why[x] || []), ...(why[y] || [])]); }
      r.forEach(t => (why[x] = why[x] || new Set()).add(t));
    }));
    const by = {};
    items.forEach((a, i) => (by[root(i)] = by[root(i)] || []).push({ id: a.id, label: a.label, detail: a.detail }));
    return Object.entries(by).filter(([, m]) => m.length > 1).map(([r, m]) => ({ kind, why: [...why[r]], members: m }));
  };
  return [...groups(P, samePerson, 'person'), ...groups(C, sameFirm, 'company')];
}

// The private page the push opens. Names come from cards and emails, so everything is escaped.
function duplicatesPage(groups, twentyUi, checked) {
  const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
  const card = g => `<section><p class="why">${g.kind === 'person' ? 'Person' : 'Company'} · ${esc(g.why.join(', '))}</p>` + g.members.map(m =>
    `<a href="${esc(twentyUi)}/object/${g.kind}/${encodeURIComponent(m.id)}" target="_blank" rel="noopener"><b>${esc(m.label)}</b>${m.detail ? `<span>${esc(m.detail)}</span>` : ''}</a>`).join('') + '</section>';
  const n = groups.length;
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Possible duplicates</title><style>
:root{color-scheme:light dark;--g:#F6EFE7;--c:#fff;--l:#E4D6C8;--i:#2A2420;--h:#5E5249;--a:#B53D17}
@media(prefers-color-scheme:dark){:root{--g:#1A1512;--c:#26201C;--l:#4A3F38;--i:#F4ECE3;--h:#D2C6BA;--a:#FF9A78}}
body{margin:0;background:var(--g);color:var(--i);font:16px/1.45 Nunito,system-ui,sans-serif}main{max-width:430px;margin:auto;padding:18px 16px 32px}
h1{font-size:28px;line-height:1.15;margin:0 0 6px}p{margin:0 0 14px;color:var(--h)}section{background:var(--c);border:1px solid var(--l);border-radius:16px;padding:12px 14px;margin:0 0 12px}
.why{margin:0 0 4px;font-size:14px}a{display:block;padding:11px 0;color:var(--a);border-top:1px solid var(--l);overflow-wrap:anywhere;text-decoration:none}a b{text-decoration:underline}span{display:block;color:var(--h);font-size:14px}
</style></head><body><main><h1>${n ? `${n} possible duplicate${n === 1 ? '' : 's'}` : 'No duplicates found'}</h1>
<p>${n ? 'Open the record you want to keep. In its menu choose <b>Merge with Another</b>, then pick the other one. Nothing is merged for you.' : 'Every person and company in Twenty looks unique.'}</p>
${groups.map(card).join('\n')}<p>Checked just now: ${esc(checked)}.</p></main></body></html>`;
}
