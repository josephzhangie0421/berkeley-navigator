export function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

// Official catalog links must be Berkeley HTTPS pages.
function source(evidence) {
  const link = element('a', evidence.title, 'source');
  const url = new URL(evidence.url);
  if (url.protocol !== 'https:' || !(url.hostname === 'berkeley.edu' || url.hostname.endsWith('.berkeley.edu'))) return element('span', 'Source URL unavailable');
  link.href = url.href; link.target = '_blank'; link.rel = 'noopener noreferrer';
  return link;
}

// Any HTTPS link, shown with its host so the reader sees where it goes.
export function externalLink(text, href, className = 'source') {
  let url;
  try { url = new URL(href); } catch { return element('span', text); }
  if (url.protocol !== 'https:') return element('span', text);
  const link = element('a', text, className);
  link.href = url.href; link.target = '_blank'; link.rel = 'noopener noreferrer'; link.title = url.hostname;
  return link;
}

const OUTCOME = {
  satisfied: 'Listed prerequisites completed',
  not_satisfied: 'Listed prerequisites not completed',
  unknown: 'Can’t fully check the listed prerequisites',
};

function explanation(result) {
  const item = element('li', `${result.course ? result.course + ': ' : ''}${result.outcome.replaceAll('_', ' ')} — ${result.reason}`);
  if (result.children.length) {
    const list = element('ul'); result.children.forEach(child => list.append(explanation(child))); item.append(list);
  }
  return item;
}

export function courseCard(course, check, onCheck) {
  const card = element('article', undefined, 'panel course');
  card.append(element('span', `${course.course_code} · ${course.units} units · Official catalog`, 'course-code'), element('h3', course.title),
    element('p', course.description), element('p', `${course.catalog_year} catalog · revision ${course.revision}`, 'muted'));
  card.append(source(course.evidence));
  for (const rule of course.requirements) {
    const section = element('section', undefined, 'requirement');
    section.append(element('strong', rule.kind.replaceAll('_', ' ')), element('blockquote', rule.raw_text), source(rule.evidence));
    card.append(section);
  }
  if (check) {
    const section = element('div', undefined, 'evaluation');
    section.append(element('strong', OUTCOME[check.evaluation.outcome]));
    const list = element('ul'); list.append(explanation(check.evaluation)); section.append(list);
    if (check.enforcement?.length) {
      section.append(element('strong', 'How enrollment is actually handled'));
      const rules = element('ul');
      check.enforcement.forEach(item => { const li = element('li', item.summary + ' '); li.append(externalLink(item.source_title, item.source_url)); rules.append(li); });
      section.append(rules);
    }
    section.append(element('p', check.evaluation.disclaimer, 'hint'));
    card.append(section);
  } else {
    const button = element('button', 'Check my prerequisites', 'secondary'); button.type = 'button';
    button.addEventListener('click', () => onCheck(course)); card.append(button);
  }
  const details = element('details'); details.append(element('summary', 'View collected source evidence'),
    element('p', `Collected ${new Date(course.evidence.collected_at).toLocaleDateString()} · ${course.evidence.verification_status}`),
    element('blockquote', course.evidence.text)); card.append(details);
  return card;
}

export function offeringCard(offerings) {
  const first = offerings[0];
  const card = element('article', undefined, 'panel course');
  card.append(element('span', `${first.course_code} · ${first.term} · Official class schedule`, 'course-code'));
  for (const o of offerings) {
    const section = element('section', undefined, 'requirement');
    section.append(element('strong', `${o.section}: ${o.instructors.length ? o.instructors.join(', ') : 'Instructor not listed'}`));
    if (o.days || o.meeting_time) section.append(element('p', [o.days, o.meeting_time, o.instruction_mode].filter(Boolean).join(' · '), 'muted'));
    if (o.hours_workload) section.append(element('p', `Official workload: ${o.hours_workload}`));
    if (o.requisites) section.append(element('p', `Enrollment rules: ${o.requisites}`));
    if (o.reserved_seats.length) {
      const list = element('ul');
      o.reserved_seats.forEach(r => list.append(element('li', `${r.seats} seats reserved: ${r.group}${r.end ? ` (until ${r.end})` : ''}`)));
      section.append(element('p', 'Reserved-seat rules (not live availability):', 'hint'), list);
    }
    if (o.class_notes.length) {
      const notes = element('details'); notes.append(element('summary', 'Class notes'));
      o.class_notes.forEach(n => notes.append(element('p', n)));
      section.append(notes);
    }
    section.append(externalLink('Open in Berkeley Class Search', o.source_url));
    card.append(section);
  }
  card.append(element('p', `Snapshot collected ${new Date(first.collected_at).toLocaleDateString()}. Check Class Search for current seats.`, 'hint'));
  return card;
}

const KIND = {
  student_discussion: 'Student discussion', course_evaluation: 'Course evaluation', grade_data: 'Grade data',
  student_guide: 'Student course guide', instructor_material: 'Instructor material', department_policy: 'Department policy',
};
const SCOPE = { individual: 'one student', aggregate: 'aggregate', instructor: 'instructor', department: 'department' };

export function insightsCard(code, items) {
  const card = element('article', undefined, 'panel course insights');
  card.append(element('span', `${code} · Student experience & practical knowledge`, 'course-code'));
  for (const item of items) {
    const section = element('section', undefined, 'requirement');
    const when = item.term || item.source_date || '';
    section.append(element('strong', `${KIND[item.source_kind] || 'Informal source'} · ${item.topic} · ${SCOPE[item.scope] || item.scope}${when ? ' · ' + when : ''}`),
      element('p', item.summary), externalLink(item.source_title, item.source_url));
    card.append(section);
  }
  card.append(element('p', 'Not official university policy. Paraphrased from the linked sources.', 'hint'));
  return card;
}

export function evidenceCard(evidence) {
  const card = element('article', undefined, 'panel course');
  card.append(element('h3', 'Official source evidence'), source(evidence),
    element('p', `Collected ${new Date(evidence.collected_at).toLocaleDateString()}`, 'muted'),
    element('blockquote', evidence.text));
  return card;
}
