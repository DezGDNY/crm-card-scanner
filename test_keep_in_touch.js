// Run: node test_keep_in_touch.js   (made-up people only)
const fs = require('fs'), assert = require('assert');
const { k, task, text, page } = new Function(fs.readFileSync(__dirname + '/keep_in_touch.js', 'utf8') + ';return {k:keepInTouch,task:kitTask,text:morningText,page:keepInTouchPage}')();
const now = Date.parse('2026-12-28T13:30:00Z'), ago = d => new Date(now - d * 864e5).toISOString(), O = { quietDays: 60, perDay: 3, everyDays: 7 }, UI = 'https://t', TZ = 'America/New_York';
const P = (id, d, o = {}) => ({ id, name: { firstName: id, lastName: '' }, createdAt: ago(d), ...o });
const N = (id, d) => ({ targetPersonId: id, createdAt: ago(d) }), L = (taskId, id) => ({ taskId, targetPersonId: id });
const K = (id, person, o = {}) => ({ id, title: 'Keep in touch: x', status: 'TODO', bodyV2: { markdown: `Hi\n\n${UI}/object/person/${person}` }, ...o });
const run = (people, d = {}, o = {}) => k({ people, noteTargets: [], taskTargets: [], tasks: [], deletedTasks: [], companies: [{ id: 'c', name: 'Acme' }], ...d }, now, { ...O, ...o }), ids = l => l.map(p => p.id).join('');
const t = (what, got, want) => { assert.deepStrictEqual(got, want, what); console.log('ok  ' + what); };
const five = ['a', 'b', 'c', 'd', 'e'].map((x, i) => P(x, 200 - i));
t('60 days counts, 59 does not', ids(run([P('a', 60), P('b', 59)]).picks), 'a');
t('a newer note takes them off; an old one does not', ids(run([P('a', 200), P('b', 200)], { noteTargets: [N('a', 3), N('b', 90)] }).picks), 'b');
t('the newest of several notes counts', run([P('a', 200)], { noteTargets: [N('a', 70), N('a', 100)] }).picks[0].days, 70);
t('an old note beats the day they were added', run([P('a', 10)], { noteTargets: [N('a', 70)] }).picks.length, 1);
t('open task: not picked; finished task: counts as contact', ids(run([P('a', 200), P('b', 200), P('c', 200)], { taskTargets: [L('1', 'a'), L('2', 'b'), L('3', 'c')],
  tasks: [{ id: '1', status: 'TODO' }, { id: '2', status: 'DONE', updatedAt: ago(5) }, { id: '3', status: 'DONE', updatedAt: ago(80) }] }).picks), 'c');
t('a task with no status counts as open', run([P('a', 200)], { taskTargets: [L('1', 'a')], tasks: [{ id: '1', status: null }] }).picks.length, 0);
t('left-out list: nowhere, not even on the page', (r => [ids(r.picks), ids(r.next)])(run([P('a', 200), P('b', 100)], {}, { leaveOut: ['a'] })), ['b', 'b']);
t('links to a company or an unknown task are ignored', run([P('a', 100)], { noteTargets: [N(null, 1)], taskTargets: [L('gone', 'a')] }).picks.length, 1);
t('longest quiet first, 3 at most, the rest wait', (r => [ids(r.picks), ids(r.next)])(run(five)), ['abc', 'abcde']);
t('no pile-up: 2 still open leaves room for 1', (r => [ids(r.picks), ids(r.inTasks)])(run(five, { tasks: [K('1', 'a'), K('2', 'b')] })), ['c', 'ab']);
t('no pile-up: 3 open, nobody new', ids(run(five, { tasks: [K('1', 'a'), K('2', 'b'), K('3', 'c')] }).picks), '');
t('other open tasks do not use up the 3', ids(run(five, { taskTargets: [L('1', 'a')], tasks: [{ id: '1', title: 'Call', status: 'TODO' }] }).picks), 'bcd');
t('our task without its link to the person: still no double', ids(run([P('a', 200)], { tasks: [K('1', 'a')] }).picks), '');
t('set to Done: off the list and room for the next', (r => [ids(r.picks), ids(r.inTasks)])(run(five, { tasks: [K('1', 'a', { status: 'DONE', updatedAt: ago(1) })] })), ['bcd', '']);
t('deleted 6 days ago: skipped; 8 days ago: back', (r => [ids(r.picks), ids(r.skipped)])(run([P('a', 200), P('b', 200)], { deletedTasks: [K('1', 'a', { deletedAt: ago(6) }), K('2', 'b', { deletedAt: ago(8) })] })), ['b', 'a']);
t('done, then deleted: still counts as contact', ids(run([P('a', 200)], { deletedTasks: [K('1', 'a', { status: 'DONE', deletedAt: ago(20) })] }).next), '');
t('deleting some other task skips nobody', ids(run([P('a', 200)], { taskTargets: [L('1', 'a')], deletedTasks: [{ id: '1', title: 'Call', status: 'TODO', deletedAt: ago(1) }] }).picks), 'a');
const made = task(run([P('ab-1', 100, { jobTitle: 'CEO', companyId: 'c' })]).picks[0], O, UI, TZ, 'me');
t('the task: title, no due date, assigned to you, the person in its text', [made.title, 'dueAt' in made, made.assigneeId, made.status, made.bodyV2.markdown.includes('CEO, Acme'), made.bodyV2.markdown.includes(UI + '/object/person/ab-1'), JSON.parse(made.bodyV2.blocknote).length], ['Keep in touch: ab-1', false, 'me', 'TODO', true, true, 5]);
t('the task we make is recognised the next day', ids(run([P('ab-1', 100)], { tasks: [{ id: '1', ...made }] }).picks), '');
t('words: both, one, only people', [text(2, 3), text(1, 0), text(0, 1)], [{ title: 'Follow-ups today', body: '2 follow-ups due or overdue.\n3 people to contact today. Tap to open your tasks in Twenty.' },
  { title: 'Follow-ups today', body: '1 follow-up due or overdue. Tap to open your tasks in Twenty.' }, { title: 'Keep in touch', body: '1 person to contact today. Tap to open your tasks in Twenty.' }]);
const h = page(run([P('a', 100, { name: { firstName: '<img src=x>' }, jobTitle: '"CEO"', companyId: 'c' }), P('b', 90)], { deletedTasks: [K('1', 'b', { deletedAt: ago(1) })] }), UI, 60, TZ);
t('names are escaped, company shown, skipped people have a date', [h.includes('<img'), h.includes('&#60;img'), h.includes('Acme'), h.includes('Back on 3 Jan')], [false, true, true, true]);
t('inside Twenty: the Ctrl+click tip and the plain-click stop are there', [h.includes('id="tip"'), h.includes('self!==top')], [true, true]);
t('empty page', page(run([]), UI, 60, TZ).includes('Nobody has been quiet'), true);
