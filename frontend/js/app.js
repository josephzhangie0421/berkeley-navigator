import { api } from './api.js';
import { element, courseCard, evidenceCard, offeringCard, insightsCard, externalLink } from './components/course.js';
const $ = id => document.getElementById(id);
let history = [], courses = [], checks = [], evidence = [], offerings = [], insights = [], busy = false;
function profile() {
  return {
    completed_courses: $('completed').value.split(/[,\n]/).map(s => s.trim()).filter(Boolean), complete: $('complete').checked,
    major: $('major').value.trim(), year: $('standing').value.trim(), goals: $('goals').value.trim(),
  };
}
function year() {
  const value = $('year').value.trim();
  if (!/^\d{4}-\d{4}$/.test(value)) throw new Error('Use a catalog year such as 2026-2027.');
  return value;
}
function scroll() { $('conversation').scrollTop = $('conversation').scrollHeight; }
function bubble(role, text) {
  const node = element('div', undefined, `bubble ${role}`); node.append(element('small', role === 'user' ? 'YOU' : 'NAVIGATOR'), element('span', text));
  $('conversation').append(node); scroll();
  return node;
}
// Answer text with [O12]/[S3]/[I7] markers -> numbered links, plus a source list.
function answerBubble(answer) {
  const node = element('div', undefined, 'bubble assistant');
  node.append(element('small', answer.mode === 'gemini' ? 'NAVIGATOR' : 'NAVIGATOR · RECORDS ONLY'));
  const byRef = Object.fromEntries(answer.citations.map((c, i) => [c.ref, { ...c, n: i + 1 }]));
  const body = element('div', undefined, 'answer');
  const text = answer.message.replace(/\*\*(.+?)\*\*/g, '$1');
  let last = 0;
  for (const m of text.matchAll(/\[([OSI]\d+)\]/g)) {
    body.append(document.createTextNode(text.slice(last, m.index)));
    const c = byRef[m[1]];
    if (c) { const sup = element('sup'); sup.append(externalLink(String(c.n), c.url, `cite ${c.kind}`)); sup.title = `${c.label}: ${c.title}`; body.append(sup); }
    last = m.index + m[0].length;
  }
  body.append(document.createTextNode(text.slice(last)));
  node.append(body);
  if (answer.citations.length) {
    const list = element('ol', undefined, 'citations');
    answer.citations.forEach(c => {
      const li = element('li'); li.append(element('span', `${c.label}: `, `tag ${c.kind}`), externalLink(c.title, c.url, 'inline-link'));
      if (c.date) li.append(element('span', ` · ${c.date}`, 'muted'));
      list.append(li);
    });
    node.append(list);
  }
  if (answer.limitations.length) node.append(element('p', answer.limitations.join(' '), 'hint'));
  $('conversation').append(node); scroll();
}
async function run(task) {
  if (busy) return;
  busy = true; document.querySelectorAll('button, input, textarea').forEach(b => b.disabled = true); $('status').textContent = 'Looking up official records and student experience…';
  try { await task(); $('status').textContent = ''; }
  catch (error) { $('status').textContent = error.message || 'Could not complete the request.'; }
  finally { busy = false; document.querySelectorAll('button, input, textarea').forEach(b => b.disabled = false); }
}
function render() {
  const nodes = courses.map(course => courseCard(course, checks.find(c => c.course_code === course.course_code), onCheck));
  const terms = {};
  offerings.forEach(o => { (terms[`${o.course_code}|${o.term}`] ||= []).push(o); });
  Object.values(terms).forEach(group => nodes.push(offeringCard(group)));
  const byCourse = {};
  insights.filter(i => i.topic !== 'enforcement' || !checks.length).forEach(i => { const key = i.course_codes[0] || `${i.subjects.join(', ')} courses`; (byCourse[key] ||= []).push(i); });
  Object.entries(byCourse).forEach(([code, items]) => nodes.push(insightsCard(code, items)));
  if (!courses.length) evidence.forEach(item => nodes.push(evidenceCard(item)));
  $('results').replaceChildren(...nodes);
}
function onCheck(course) {
  run(async () => {
    const result = await api('/api/prerequisites/check', { course_code: course.course_code, catalog_year: year(), profile: profile() });
    checks = checks.filter(c => c.course_code !== result.course_code); checks.push(result); render();
  });
}
async function ask(message) {
  await run(async () => {
    const request = { message, catalog_year: year(), profile: profile(), history: history.slice(-12) };
    bubble('user', message); $('message').value = '';
    const answer = await api('/api/chat', request);
    answerBubble(answer);
    // Keep follow-ups grounded in the same courses without storing tool transcripts.
    history.push({role:'user',text:message},{role:'assistant',text:`${answer.message}\nCourses: ${answer.courses.map(c => c.course_code).join(', ')}`.slice(0,4000)});
    history = history.slice(-12);
    courses = answer.courses; checks = answer.checks; evidence = answer.evidence; offerings = answer.offerings || []; insights = answer.insights || [];
    render();
  });
}
$('chat-form').addEventListener('submit', event => { event.preventDefault(); const message = $('message').value.trim(); if (message) ask(message); });
$('message').addEventListener('keydown', event => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); $('chat-form').requestSubmit(); } });
$('search-form').addEventListener('submit', event => {
  event.preventDefault(); run(async () => {
    courses = await api(`/api/courses?${new URLSearchParams({query:$('search').value.trim(),catalog_year:year()})}`);
    checks = []; evidence = []; offerings = []; insights = []; render();
    bubble('assistant', courses.length ? `Found ${courses.length} course${courses.length === 1 ? '' : 's'}. Ask a question about any of them for advice.` : 'No matching courses in the current knowledge base.');
  });
});
document.querySelectorAll('[data-question]').forEach(button => button.addEventListener('click', () => ask(button.dataset.question)));
$('reset').addEventListener('click', () => {
  history=[];courses=[];checks=[];evidence=[];offerings=[];insights=[];
  for (const id of ['completed','major','standing','goals','message','search']) $(id).value='';
  $('complete').checked=false; $('conversation').replaceChildren(); render(); $('status').textContent='Session cleared.';
});
for (const id of ['completed','complete']) $(id).addEventListener('input', () => { checks=[]; render(); });
$('year').addEventListener('change', () => { courses=[];checks=[];history=[];evidence=[];offerings=[];insights=[];$('conversation').replaceChildren();render(); });
api('/api/health').then(result => {
  $('connection').textContent = !result.database_configured ? 'Database setup pending' : result.gemini_configured ? 'Connected' : 'Connected · records-only mode (no AI key)';
}).catch(() => { $('connection').textContent='Service offline'; });
