"""Build reviewed catalog candidates from official catalog records (AI review, 2026-12-17).
Usage: python scripts/build_reviewed.py OUTPUT.json
Inputs: database/seeds/official-records-2026-12-17.json (first 21 courses),
        database/seeds/official-records-2026-12-17b.json (CS/DS/Stat coverage extension),
        database/seeds/candidates.json (aliases of the original import).
"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT/'database/seeds/official-records-2026-12-17.json').read_text())
R.update(json.loads((ROOT/'database/seeds/official-records-2026-12-17b.json').read_text()))
OLD = {c['course_code']: c for c in json.loads((ROOT/'database/seeds/candidates.json').read_text())}

def C(code): return {'op': 'course', 'course': code}
def ALL(*xs): return {'op': 'all', 'items': list(xs)}
def ANY(*xs): return {'op': 'any', 'items': list(xs)}
def U(reason): return {'op': 'unknown', 'reason': reason}
NONE = {'op': 'none', 'reason': 'The official catalog lists no course enrollment requirements for this course.'}
GRADE = U('A grade of C- or better, or Pass, is required. Grades are not checked.')
CONSENT = U('Consent of instructor is a documented alternative. Consent cannot be checked and does not guarantee enrollment.')
CREDIT = U('Credit restriction: informational, not an enrollment prerequisite.')
def rule(kind, raw, expr): return {'kind': kind, 'raw_text': raw, 'expression': expr}
C8 = [C('DATA C8'), C('COMPSCI C8'), C('STAT C8'), C('INFO C8')]
C88C = [C('DATA C88C'), C('COMPSCI C88C')]
C100 = [C('DATA C100'), C('STAT C100'), C('COMPSCI C100')]
C140 = [C('DATA C140'), C('STAT C140')]
PROGRAMMING = ANY(C('COMPSCI 61A'), *C88C, *C8, C('COMPSCI 61B'), C('ENGIN 7'), U('Other programming experience is not checked.'))
CALC_YEAR = ANY(ALL(C('MATH 51'), C('MATH 52')), ALL(C('MATH 1A'), C('MATH 1B')), ALL(C('MATH 10A'), C('MATH 10B')),
                U('Other calculus sequences, including exam credit, are not checked.'))
def L(code, i): return R[code]['requirement_lines'][i]
def before(code, i, marker): return L(code, i).split(marker)[0]
def after(code, i, marker): return marker.strip() + L(code, i).split(marker)[1]
def lst(code): return '\n'.join(R[code]['list_lines'])

RULES = {
 'COMPSCI 61A': [
   rule('prerequisite', L('COMPSCI 61A', 0), ANY(C('MATH 1A'), C('MATH 10A'), C('MATH 16A'),
        U('MATH 1A (now MATH 51) may be taken concurrently. Concurrent enrollment is not checked.'))),
   rule('prerequisite', L('COMPSCI 61A', 1), U('Programming experience equivalent to the AP exam cannot be checked.'))],
 'COMPSCI 61B': [rule('prerequisite', L('COMPSCI 61B', 0), ANY(C('COMPSCI 61A'), C('COMPSCI 88'), *C88C, C('ENGIN 7')))],
 'COMPSCI 61BL': [rule('prerequisite', L('COMPSCI 61BL', 0), ANY(C('COMPSCI 61A'), C('COMPSCI 88'), *C88C, C('ENGIN 7')))],
 'COMPSCI 61C': [
   rule('prerequisite', L('COMPSCI 61C', 0), C('COMPSCI 61A')),
   rule('prerequisite', L('COMPSCI 61C', 1), ANY(C('COMPSCI 61B'), C('COMPSCI 61BL'), U('Equivalent programming experience cannot be checked.')))],
 'COMPSCI 70': [rule('prerequisite', L('COMPSCI 70', 0),
   U('Mathematical maturity and programming experience cannot be checked. The official sentence appears garbled ("gained in 3").'))],
 'COMPSCI 160': [rule('prerequisite', L('COMPSCI 160', 0), ANY(C('COMPSCI 61B'), C('COMPSCI 61BL')))],
 'COMPSCI 161': [rule('prerequisite', L('COMPSCI 161', 0), ALL(C('COMPSCI 61B'), C('COMPSCI 61C'), C('COMPSCI 70')))],
 'COMPSCI 162': [rule('prerequisite', L('COMPSCI 162', 0), ALL(C('COMPSCI 61B'), C('COMPSCI 61C'), C('COMPSCI 70')))],
 'COMPSCI 164': [rule('prerequisite', L('COMPSCI 164', 0), ALL(C('COMPSCI 61B'), C('COMPSCI 61C')))],
 'COMPSCI 168': [rule('prerequisite', L('COMPSCI 168', 0), C('COMPSCI 61B')),
                 rule('recommendation', L('COMPSCI 168', 1), C('COMPSCI 61C'))],
 'COMPSCI 169A': [rule('prerequisite', L('COMPSCI 169A', 0), ANY(*C88C, C('COMPSCI 61A'), C('COMPSCI 47A'))),
                  rule('prerequisite', L('COMPSCI 169A', 1), ANY(C('COMPSCI 61B'), C('COMPSCI 61BL'), C('COMPSCI 47B')))],
 'COMPSCI 170': [rule('prerequisite', L('COMPSCI 170', 0), ALL(C('COMPSCI 61B'), C('COMPSCI 70')))],
 'COMPSCI 184': [rule('prerequisite', L('COMPSCI 184', 0), C('COMPSCI 61B')),
                 rule('prerequisite', L('COMPSCI 184', 1), ANY(C('MATH 54'), C('MATH 110'))),
                 rule('prerequisite', L('COMPSCI 184', 2), U('C++ programming ability and the listed math background cannot be checked.'))],
 'COMPSCI 186': [rule('prerequisite', '\n'.join(R['COMPSCI 186']['requirement_lines']), ANY(C('COMPSCI 61C'), C('COMPSCI 47C'),
   U('Transfer students may take COMPSCI 47C as a co-requisite. Concurrent enrollment is not checked.')))],
 'COMPSCI 188': [rule('prerequisite', L('COMPSCI 188', 0), ALL(C('COMPSCI 61A'), C('COMPSCI 61B'), C('COMPSCI 70')))],
 # Founder decision (02_MVP_SPECIFICATION): instructor consent is an alternative to the listed prerequisites.
 'COMPSCI 189': [rule('prerequisite', L('COMPSCI 189', 0), ANY(ALL(C('MATH 53'), C('MATH 54'), C('COMPSCI 70')), CONSENT))],
 'DATA C8': [rule('prerequisite', L('DATA C8', 0), {'op': 'none', 'reason': 'The official catalog states this course may be taken on its own.'})],
 'DATA C88C': [rule('prerequisite', '(No course enrollment requirement section shown.)', NONE)],
 'DATA 89': [
   rule('prerequisite', lst('DATA 89') + '\n' + L('DATA 89', 1),
        ALL(ANY(C('MATH 51'), C('MATH 1A'), C('MATH 16A'), C('MATH 10A'), C('MATH N1A')), GRADE)),
   rule('prerequisite', L('DATA 89', 3), ALL(ANY(*C8, ALL(C('STAT 20'), ANY(C('COMPSCI 61A'), *C88C))), GRADE))],
 'DATA C100': [
   rule('prerequisite', before('DATA C100', 0, ' Corequisite:'),
        ALL(ANY(*C8, C('STAT 20')), ANY(C('COMPSCI 61A'), *C88C, C('ENGIN 7')), GRADE)),
   rule('corequisite', after('DATA C100', 0, ' Corequisite:'),
        ANY(C('MATH 54'), C('MATH 56'), C('MATH 110'), C('ELENG 66'), C('PHYSICS 89'),
            U('Equivalent linear algebra and concurrent enrollment are not checked.')))],
 'DATA C101': [rule('prerequisite', L('DATA C101', 0), ALL(
   ANY(C('COMPSCI 61B'), C('INFO 206B'), U('Equivalent programming courses are not checked.')),
   ANY(*C100, C('COMPSCI 189'), C('INFO 251'), C('DATA 144'), U('Equivalent upper-division data science courses are not checked.')), GRADE))],
 'DATA C102': [
   rule('prerequisite', before('DATA C102', 0, ' Data/Stat C140 or EECS 126 are preferred'),
        ALL(ANY(C('MATH 54'), C('MATH 56'), C('MATH 110'), C('STAT 89A'), C('PHYSICS 89'), ALL(C('ELENG 64'), C('ELENG 66'))),
            ANY(*C100), ANY(C('EECS 126'), *C140, C('STAT 134'), C('INDENG 172'), C('MATH 106')), GRADE)),
   rule('recommendation', 'Data/Stat C140 or EECS 126 are preferred', ANY(*C140, C('EECS 126')))],
 'DATA C104': [rule('prerequisite', '(No course enrollment requirement section shown.)', NONE)],
 'DATA C140': [
   rule('prerequisite', before('DATA C140', 0, ' Corequisite:'),
        ALL(ANY(*C8, ALL(C('STAT 20'), ANY(C('COMPSCI 61A'), *C88C))),
            ANY(ALL(C('MATH 1A'), C('MATH 1B')), ALL(C('MATH 51'), C('MATH 52')), U('Higher-level calculus can substitute. Not checked.')),
            GRADE)),
   rule('corequisite', after('DATA C140', 0, ' Corequisite:'),
        ANY(C('MATH 54'), C('MATH 56'), C('ELENG 64'), C('MATH 110'), U('Equivalent linear algebra and concurrent enrollment are not checked.')))],
 'DATA 144': [rule('prerequisite', L('DATA 144', 0), ANY(*C100, U('This is a corequisite: it may be taken concurrently. Concurrent enrollment is not checked.')))],
 'DATA 145': [
   rule('prerequisite', '\n'.join(R['DATA 145']['list_lines'][:2]) + '\n' + L('DATA 145', 1), ALL(C('MATH 53'), ANY(*C100), GRADE)),
   rule('prerequisite', '\n'.join(R['DATA 145']['list_lines'][2:]) + '\n' + L('DATA 145', 3), ALL(ANY(*C140, C('EECS 126')), GRADE))],
 'DATA C182': [
   rule('prerequisite', L('DATA C182', 0), ALL(C('MATH 53'), C('MATH 54'), C('COMPSCI 61B'))),
   rule('prerequisite', L('DATA C182', 1), ANY(C('COMPSCI 70'), C('STAT 134'))),
   rule('recommendation', L('DATA C182', 2), C('COMPSCI 189'))],
 'EECS 126': [
   rule('recommendation', L('EECS 126', 0), C('COMPSCI 70')),
   rule('prerequisite', L('EECS 126', 1), ANY(C('MATH 54'), C('MATH 56'), C('MATH 110'), U('Other linear algebra background is not checked.')))],
 'EECS 127': [rule('prerequisite', L('EECS 127', 0), ANY(ALL(C('ELENG 64'), C('ELENG 66')), CONSENT))],
 'ELENG 64': [rule('prerequisite', lst('ELENG 64'), C('MATH 54'))],
 'ELENG 66': [rule('prerequisite', lst('ELENG 66'), C('MATH 54'))],
 'MATH 51': [rule('prerequisite', L('MATH 51', 0), U('High school mathematics background cannot be checked.'))],
 'MATH 52': [rule('prerequisite', L('MATH 52', 0), ANY(C('MATH 51'), C('MATH 1A')))],
 'MATH 53': [rule('prerequisite', '\n'.join(R['MATH 53']['requirement_lines']), ANY(C('MATH 52'), C('MATH 1B'), C('MATH N1B')))],
 'MATH 54': [rule('prerequisite', L('MATH 54', 0), ANY(C('MATH 52'), C('MATH 1B'), C('MATH N1B'), C('MATH 10B'), C('MATH N10B')))],
 'MATH 55': [rule('prerequisite', L('MATH 55', 0).split(' 51(previously')[0], U('Mathematical maturity cannot be checked.')),
             rule('recommendation', '51(previously 1A)-52(previously 1B) recommended.', ALL(ANY(C('MATH 51'), C('MATH 1A')), ANY(C('MATH 52'), C('MATH 1B'))))],
 'MATH 56': [rule('prerequisite', L('MATH 56', 0), ANY(C('MATH 52'), C('MATH 1B'), C('MATH N1B'), C('MATH 10B'), C('MATH N10B')))],
 'MATH 110': [rule('prerequisite', L('MATH 110', 0) + '\n' + L('MATH 110', 1),
                   ANY(C('MATH 54'), C('MATH 56'), U('Equivalent linear algebra content is not checked.'))),
              rule('recommendation', L('MATH 110', 2) + '\n' + L('MATH 110', 3), ANY(C('MATH 55'), C('MATH 74')))],
 'STAT 20': [rule('prerequisite', L('STAT 20', 0), ANY(C('MATH 1A'), C('MATH 16A'), C('MATH 10A'), C('MATH 10B'), C('MATH 51'), CONSENT))],
 'STAT 133': [rule('prerequisite', '(No course enrollment requirement section shown.)', NONE)],
 'STAT 134': [rule('prerequisite', L('STAT 134', 0), CALC_YEAR)],
 'STAT 135': [
   rule('prerequisite', before('STAT 135', 0, ' Strongly recommended'),
        ALL(ANY(C('STAT 134'), C('STAT 140')),
            ANY(C('MATH 54'), C('ELENG 16A'), C('STAT 89A'), C('MATH 110'), U('Equivalent linear algebra is not checked.')))),
   rule('recommendation', after('STAT 135', 0, ' Strongly recommended'), C('STAT 133'))],
 'STAT 150': [rule('prerequisite', L('STAT 150', 0), ANY(C('STAT 101'), C('STAT 103A'), C('STAT 134')))],
 'STAT 151A': [rule('prerequisite', L('STAT 151A', 0), C('STAT 135')),
               rule('recommendation', L('STAT 151A', 1), C('STAT 133'))],
 'STAT 152': [rule('prerequisite', L('STAT 152', 0), ANY(C('STAT 101'), C('STAT 134'))),
              rule('recommendation', L('STAT 152', 1), ALL(C('STAT 133'), C('STAT 135')))],
 'STAT 153': [rule('prerequisite', L('STAT 153', 0), ANY(C('STAT 134'), CONSENT)),
              rule('recommendation', L('STAT 153', 1), ANY(C('STAT 133'), C('STAT 135')))],
 'STAT 154': [
   rule('prerequisite', before('STAT 154', 0, ' Recommended prerequisite:'), ALL(
     ANY(C('MATH 53'), U('Equivalent multivariable calculus is not checked.')),
     ANY(C('MATH 54'), C('ELENG 66'), C('STAT 89A'), C('MATH 110'), U('Equivalent linear algebra is not checked.')),
     ANY(C('STAT 135'), ALL(ANY(*C140), ANY(*C100)), U('Equivalent statistics background is not checked.')),
     PROGRAMMING)),
   rule('recommendation', after('STAT 154', 0, ' Recommended prerequisite:'), ANY(C('MATH 55'), U('Equivalent exposure to counting arguments is not checked.')))],
 'STAT 155': [rule('prerequisite', L('STAT 155', 0), ANY(C('STAT 101'), C('STAT 134')))],
 'STAT 158': [rule('prerequisite', L('STAT 158', 0), ANY(ALL(C('STAT 134'), C('STAT 135')), CONSENT)),
              rule('prerequisite', L('STAT 158', 1), U('Experience with R, or consent of instructor, cannot be checked.'))],
 'STAT 159': [rule('prerequisite', L('STAT 159', 0), ANY(ALL(C('STAT 133'), C('STAT 134'), C('STAT 135')), U('Equivalent courses are not checked.')))],
 'STAT 165': [
   rule('prerequisite', before('STAT 165', 0, ' Strongly Recommended:'), ANY(ALL(
     ANY(C('STAT 134'), *C140, C('EECS 126'), C('MATH 106'), C('INDENG 172'), U('Equivalent probability courses are not checked.')),
     ANY(C('COMPSCI 61A'), *C88C, *C8, U('Familiarity with Python is not checked.'))), CONSENT)),
   rule('recommendation', after('STAT 165', 0, ' Strongly Recommended:'), ANY(C('COMPSCI 61A'), *C88C))],
}

ALIASES = {  # documented former numbers and cross-listings from the official pages
 'MATH 51': ['MATH 1A'], 'MATH 52': ['MATH 1B'], 'ELENG 64': ['EECS 16B', 'ELENG 16B'], 'ELENG 66': ['EECS 16A', 'ELENG 16A'],
 'DATA C101': ['DATA 101'], 'DATA C104': ['HISTORY C184D', 'STS C104D'], 'COMPSCI 61BL': [],
}

def evidence_text(code, r):
    parts = [f"{code} - {r['title']}", f"Units: {r['units']}", f"Course Description: {r['description']}"]
    if r.get('formerly'): parts.append(f"Formerly Known As: {r['formerly']}")
    parts += [f"Course Enrollment Requirement: {l}" for l in r['requirement_lines']]
    parts += [f"Listed course: {l}" for l in r.get('list_lines', [])]
    if not r['requirement_lines'] and not r.get('list_lines'):
        parts.append('(No course enrollment requirement section shown.)')
    if r['credit_restriction']: parts.append(f"Credit Restrictions: {r['credit_restriction']}")
    return '\n'.join(parts)

out = []
for code, r in R.items():
    rules = list(RULES[code])
    if r['credit_restriction']:
        rules.append(rule('credit_restriction', r['credit_restriction'], CREDIT))
    text = evidence_text(code, r)
    for x in rules:  # every raw_text line must come from the official page
        assert all(line.strip() in text for line in x['raw_text'].split('\n')), (code, x['raw_text'])
    aliases = OLD[code]['aliases'] if code in OLD else ALIASES.get(code, [])
    out.append({
        'course_code': code, 'department': code.split()[0], 'title': r['title'], 'description': r['description'],
        'description_kind': 'verbatim', 'units': r['units'], 'catalog_year': '2026-2027', 'aliases': aliases,
        'source': {'url': r['url'], 'title': f'UC Berkeley Catalog — {code}', 'text': text,
                   'collected_at': r['collected_at'], 'verification_status': 'unverified'},
        'requirements': rules})
missing = set(R) - set(RULES)
assert not missing, missing
Path(sys.argv[1]).write_text(json.dumps(out, indent=2, ensure_ascii=False) + '\n')
print('wrote', len(out))
