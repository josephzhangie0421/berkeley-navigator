"""Build reviewed candidates from official catalog records.
Usage: python scripts/build_reviewed.py database/seeds/official-records-2026-12-17.json database/seeds/candidates.json OUTPUT.json
"""
import json, sys
from pathlib import Path
R = json.loads(Path(sys.argv[1]).read_text())
OLD = {c['course_code']: c for c in json.loads(Path(sys.argv[2]).read_text())}

def C(code): return {'op': 'course', 'course': code}
def ALL(*xs): return {'op': 'all', 'items': list(xs)}
def ANY(*xs): return {'op': 'any', 'items': list(xs)}
def U(reason): return {'op': 'unknown', 'reason': reason}
GRADE = U('A grade of C- or better, or Pass, is required. Grades are not checked.')
CONSENT = U('Consent of instructor can substitute. Consent cannot be checked.')
def rule(kind, raw, expr): return {'kind': kind, 'raw_text': raw, 'expression': expr}
CREDIT = U('Credit restriction: informational, not an enrollment prerequisite.')
C8 = [C('DATA C8'), C('COMPSCI C8'), C('STAT C8'), C('INFO C8')]
C88C = [C('DATA C88C'), C('COMPSCI C88C')]

def lines(code): return R[code]['requirement_lines']

RULES = {
 'COMPSCI 61A': [
   rule('prerequisite', lines('COMPSCI 61A')[0], ANY(C('MATH 1A'), C('MATH 10A'), C('MATH 16A'),
        U('MATH 1A may be taken concurrently. Concurrent enrollment is not checked.'))),
   rule('prerequisite', lines('COMPSCI 61A')[1], U('Programming experience cannot be checked.'))],
 'COMPSCI 61B': [rule('prerequisite', lines('COMPSCI 61B')[0],
   ANY(C('COMPSCI 61A'), C('COMPSCI 88'), *C88C, C('ENGIN 7')))],
 'COMPSCI 61C': [
   rule('prerequisite', lines('COMPSCI 61C')[0], C('COMPSCI 61A')),
   rule('prerequisite', lines('COMPSCI 61C')[1], ANY(C('COMPSCI 61B'), C('COMPSCI 61BL'),
        U('Equivalent programming experience cannot be checked.')))],
 'COMPSCI 70': [rule('prerequisite', lines('COMPSCI 70')[0],
   U('Mathematical maturity and programming experience cannot be checked. The official sentence appears garbled ("gained in 3").'))],
 'COMPSCI 162': [rule('prerequisite', lines('COMPSCI 162')[0], ALL(C('COMPSCI 61B'), C('COMPSCI 61C'), C('COMPSCI 70')))],
 'COMPSCI 170': [rule('prerequisite', lines('COMPSCI 170')[0], ALL(C('COMPSCI 61B'), C('COMPSCI 70')))],
 'COMPSCI 186': [rule('prerequisite', '\n'.join(lines('COMPSCI 186')), ANY(C('COMPSCI 61C'), C('COMPSCI 47C'),
   U('Transfer students may take COMPSCI 47C as a co-requisite. Concurrent enrollment is not checked.')))],
 'COMPSCI 188': [rule('prerequisite', lines('COMPSCI 188')[0], ALL(C('COMPSCI 61A'), C('COMPSCI 61B'), C('COMPSCI 70')))],
 # Scope of "or consent of instructor" is ambiguous; outer placement never yields a false "not satisfied".
 'COMPSCI 189': [rule('prerequisite', lines('COMPSCI 189')[0], ANY(ALL(C('MATH 53'), C('MATH 54'), C('COMPSCI 70')), CONSENT))],
 'DATA C8': [rule('prerequisite', lines('DATA C8')[0],
   {'op': 'none', 'reason': 'The official catalog states this course may be taken on its own.'})],
 'DATA C88C': [],  # No enrollment-requirement section on the official page (checked in 4 separate loads).
 'DATA C100': [
   rule('prerequisite', lines('DATA C100')[0].split(' Corequisite:')[0],
        ALL(ANY(*C8, C('STAT 20')), ANY(C('COMPSCI 61A'), *C88C, C('ENGIN 7')), GRADE)),
   rule('corequisite', 'Corequisite:' + lines('DATA C100')[0].split(' Corequisite:')[1],
        ANY(C('MATH 54'), C('MATH 56'), C('MATH 110'), C('ELENG 66'), C('PHYSICS 89'),
            U('Equivalent linear algebra and concurrent enrollment are not checked.')))],
 'DATA C102': [
   rule('prerequisite', lines('DATA C102')[0].split(' Data/Stat C140 or EECS 126 are preferred')[0],
        ALL(ANY(C('MATH 54'), C('MATH 56'), C('MATH 110'), C('STAT 89A'), C('PHYSICS 89'), ALL(C('ELENG 64'), C('ELENG 66'))),
            ANY(C('DATA C100'), C('STAT C100'), C('COMPSCI C100')),
            ANY(C('EECS 126'), C('DATA C140'), C('STAT C140'), C('STAT 134'), C('INDENG 172'), C('MATH 106')),
            GRADE)),
   rule('recommendation', 'Data/Stat C140 or EECS 126 are preferred', ANY(C('DATA C140'), C('STAT C140'), C('EECS 126')))],
 'DATA C140': [
   rule('prerequisite', lines('DATA C140')[0].split(' Corequisite:')[0],
        ALL(ANY(*C8, ALL(C('STAT 20'), ANY(C('COMPSCI 61A'), *C88C))),
            ANY(ALL(C('MATH 1A'), C('MATH 1B')), ALL(C('MATH 51'), C('MATH 52')),
                U('Higher-level calculus can substitute. Not checked.')),
            GRADE)),
   rule('corequisite', 'Corequisite:' + lines('DATA C140')[0].split(' Corequisite:')[1],
        ANY(C('MATH 54'), C('MATH 56'), C('ELENG 64'), C('MATH 110'),
            U('Equivalent linear algebra and concurrent enrollment are not checked.')))],
 'DATA C182': [
   rule('prerequisite', lines('DATA C182')[0], ALL(C('MATH 53'), C('MATH 54'), C('COMPSCI 61B'))),
   rule('prerequisite', lines('DATA C182')[1], ANY(C('COMPSCI 70'), C('STAT 134'))),
   rule('recommendation', lines('DATA C182')[2], C('COMPSCI 189'))],
 'EECS 126': [
   rule('recommendation', lines('EECS 126')[0], C('COMPSCI 70')),
   rule('prerequisite', lines('EECS 126')[1], U('Familiarity with linear algebra cannot be checked.'))],
 'EECS 127': [rule('prerequisite', lines('EECS 127')[0], ANY(ALL(C('ELENG 64'), C('ELENG 66')), CONSENT))],
 'MATH 53': [rule('prerequisite', '\n'.join(lines('MATH 53')), ANY(C('MATH 52'), C('MATH 1B'), C('MATH N1B')))],
 'MATH 54': [rule('prerequisite', lines('MATH 54')[0], ANY(C('MATH 52'), C('MATH 1B'), C('MATH N1B'), C('MATH 10B'), C('MATH N10B')))],
 'STAT 134': [rule('prerequisite', lines('STAT 134')[0], U('Calculus background cannot be checked from the wording "one year of calculus".'))],
 'STAT 135': [
   rule('prerequisite', lines('STAT 135')[0].split(' Strongly recommended')[0],
        ALL(ANY(C('STAT 134'), C('STAT 140')),
            ANY(C('MATH 54'), C('ELENG 16A'), C('STAT 89A'), C('MATH 110'), U('Equivalent linear algebra is not checked.')))),
   rule('recommendation', 'Strongly recommended' + lines('STAT 135')[0].split(' Strongly recommended')[1], C('STAT 133'))],
}

def evidence_text(code, r):
    parts = [f"{code} - {r['title']}", f"Units: {r['units']}", f"Course Description: {r['description']}"]
    if r['formerly']: parts.append(f"Formerly Known As: {r['formerly']}")
    parts += [f"Course Enrollment Requirement: {l}" for l in r['requirement_lines']] or ['(No course enrollment requirement section shown.)']
    if r['credit_restriction']: parts.append(f"Credit Restrictions: {r['credit_restriction']}")
    return '\n'.join(parts)

out = []
for code, r in R.items():
    rules = list(RULES[code])
    if r['credit_restriction']:
        rules.append(rule('credit_restriction', r['credit_restriction'], CREDIT))
    for x in rules:  # every raw_text must come from the official page
        assert all(part.strip() in evidence_text(code, r) for part in x['raw_text'].split('\n')), (code, x['raw_text'])
    old = OLD[code]
    out.append({
        'course_code': code, 'department': code.split()[0], 'title': r['title'],
        'description': r['description'], 'description_kind': 'verbatim', 'units': r['units'],
        'catalog_year': '2026-2027', 'aliases': old['aliases'],
        'source': {'url': r['url'], 'title': f'UC Berkeley Catalog — {code}', 'text': evidence_text(code, r),
                   'collected_at': r['collected_at'], 'verification_status': 'unverified'},
        'requirements': rules})
Path(sys.argv[3]).write_text(json.dumps(out, indent=2, ensure_ascii=False) + '\n')
print('wrote', len(out))
