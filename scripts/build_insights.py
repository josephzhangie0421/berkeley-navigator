import json
OUT=[]
def add(codes=(),subjects=(),topic='other',summary='',kind='',scope='',url='',title='',term=None,date=None,collected='2026-12-18T01:30:00Z',sample=None,quote=None):
    OUT.append({k:v for k,v in dict(course_codes=list(codes),subjects=list(subjects),topic=topic,summary=summary,quote=quote,source_kind=kind,scope=scope,
        sample_size=sample,source_url=url,source_title=title,source_date=date,term=term,collected_at=collected).items() if v is not None})

EECS_CS='https://eecs.berkeley.edu/resources/undergrads/cs/enrollment-policy/'
EECS_EE='https://eecs.berkeley.edu/resources/undergrads/faqs/getting-into-ee-classes'
CDSS='https://cdss.berkeley.edu/classes-enrollment-info'
STATPOL='https://statistics.berkeley.edu/node/7363'
STATCORE='https://statistics.berkeley.edu/academics/undergrad/major/upper-division-requirements-core-and-electives'
DSUD='https://cdss.berkeley.edu/dsus/academics/requirements-upper-division'
D='department_policy'
add(subjects=['COMPSCI'],topic='enforcement',kind=D,scope='department',url=EECS_CS,title='EECS: CS course enrollment policy',collected='2026-12-18T00:40:00Z',
    summary='EECS says prerequisites for CS classes are generally strongly recommended and not formally enforced, unless the class notes on classes.berkeley.edu say otherwise. Formally enforced prerequisites block enrollment without a C- or better; informally enforced ones let students enroll but may drop them before classes start. Students who want an exception should contact the instructor.')
add(subjects=['COMPSCI'],topic='enforcement',kind=D,scope='department',url=EECS_CS,title='EECS: CS course enrollment policy',collected='2026-12-18T00:40:00Z',
    summary='All upper-division CS enrollments are restricted by major. Only CS 168 and CS 188 are open to any UC Berkeley undergraduate; declared CS, EECS and ECE majors can enroll in Phase 1; Data Science majors get reserved seats in specific classes; undeclared L&S students cannot enroll or waitlist during the academic year.')
add(subjects=['EECS','ELENG'],topic='enforcement',kind=D,scope='department',url=EECS_EE,title='EECS: Getting into EE classes',collected='2026-12-18T00:40:00Z',
    summary='EECS says prerequisites for EECS and EE classes are generally strongly recommended rather than formally enforced. Some classes enforce them formally (the system blocks enrollment without a C- or better); the class notes on classes.berkeley.edu say which. For exceptions to informally enforced prerequisites, contact the instructor.')
add(subjects=['DATA'],topic='enforcement',kind=D,scope='department',url=CDSS,title='CDSS: Getting into Data classes',collected='2026-12-18T00:40:00Z',
    summary='CDSS enforces prerequisites and corequisites for most Data classes and allows only the substitutions it lists; it states it does not consider other exceptions. Requests to clear an approved substitute must be submitted before Phase 1 and usually take 1-2 business days. Prerequisites need a C- or better; a prerequisite in progress at Berkeley counts for enrolling in the next semester.')
add(codes=['DATA C100'],topic='enforcement',kind=D,scope='department',url=CDSS,title='CDSS: Getting into Data classes',collected='2026-12-18T00:40:00Z',
    summary='For enrolling in Data C100 only, CDSS accepts Stat 21, W21, 135, PH 142 or IndEng 165 in place of Data C8 when combined with CS 61A or Data C88C (these do not count for the Data Science major); CS 47A plus an approved transfer course can replace CS 61A; Stat 89A or Math 91 (Fall 2022) satisfied the linear-algebra corequisite.')
add(subjects=['STAT'],topic='enforcement',kind=D,scope='department',url=STATPOL,title='Statistics: Course enrollment information',term='Fall 2026',collected='2026-12-18T00:40:00Z',
    summary='Statistics says most of its courses have prerequisites that students are responsible for satisfying, but only select courses have them enforced by the enrollment system. Enforced courses have enrollment appeal forms; an approved appeal receives a permission number.')
add(codes=['STAT 151A','STAT 154'],topic='enforcement',kind=D,scope='department',url=STATPOL,title='Statistics: Course enrollment information',term='Fall 2026',collected='2026-12-18T00:40:00Z',
    summary='For Fall 2026, Statistics listed STAT 151A (STAT 135) and STAT 154 (MATH 53, MATH 54, and STAT 135 or Data C100 plus C140) among the few courses whose prerequisites the enrollment system enforces, each with an appeal form.')
add(codes=['STAT 134','DATA C140','EECS 126'],topic='equivalence',kind=D,scope='department',url=STATCORE,title='Statistics major: core and electives',collected='2026-12-18T00:45:00Z',
    summary='For the Statistics major probability core, the department accepts STAT 134 or DATA C140, with EECS 126 or MATH 106 as alternatives.')
add(codes=['STAT 134','DATA C140','EECS 126'],topic='equivalence',kind=D,scope='department',url=DSUD,title='Data Science major: upper-division requirements',collected='2026-12-18T00:45:00Z',
    summary='The Data Science major probability requirement can be met by DATA/STAT C140, EECS 126, IND ENG 172, MATH 106 or STAT 134.')

# BerkeleyTime grade data (aggregate, all semesters on record)
bt=json.load(open('database/seeds/berkeleytime-2026-12-17.json'))
for code,(letter,gpa,url) in bt.items():
    add(codes=[code],topic='grades',kind='grade_data',scope='aggregate',url=url,title=f'Berkeleytime grade distribution: {code}',term='All semesters on record',collected='2026-12-18T01:40:00Z',
        summary=f'Across all semesters and instructors on record, the average grade in {code} is {letter} ({gpa} on a 4.0 scale), according to Berkeleytime, which sources grade data from Berkeley\'s CalAnswers database.')

H='https://hkn.eecs.berkeley.edu/courseguides/'
def hkn(code,path,topic,summary,edited='Summer 2020'):
    add(codes=[code],topic=topic,kind='student_guide',scope='aggregate',url=H+path,title=f'HKN student course guide: {code}',term=f'Guide last edited {edited}',collected='2026-12-18T01:35:00Z',summary=summary)
hkn('COMPSCI 61A','CS/61A','workload','HKN\'s student guide estimates 3-4 hours a week outside class, plus an extra 6-10 hours in project weeks; coursework is weekly coding assignments and labs, four projects (usually in pairs), two or three midterms and a final.')
hkn('COMPSCI 61A','CS/61A','preparation','The guide notes there is no formal programming prerequisite, but most students have some prior programming experience; CS 10 or Data 8 are lighter options, and most intended CS majors take 61A in their first semester.')
hkn('COMPSCI 61B','CS/61B','workload','HKN\'s guide estimates about 5 hours a week outside class, more when projects are assigned, and says most of the time goes into projects. It notes the workload has varied noticeably by professor.')
hkn('COMPSCI 61B','CS/61B','sequencing','The guide recommends taking 61B early, since most CS research and job opportunities expect data structures and algorithms.')
hkn('COMPSCI 61C','CS/61C','workload','HKN\'s guide says the two-week projects are what most students find hardest and can take significant time; homework takes about 2-4 hours each. It advises starting projects early because shared servers slow down near deadlines.')
hkn('COMPSCI 70','CS/70','workload','HKN\'s guide describes a steady workload, with weekly problem sets taking 10-15 hours.','Spring 2023')
hkn('COMPSCI 70','CS/70','preparation','The guide recommends mathematical maturity, concretely a college-level math course such as Math 1A/1B, 16A/16B or linear algebra, and experience with math beyond plug-and-chug calculation.','Spring 2023')
hkn('COMPSCI 70','CS/70','sequencing','The guide suggests taking CS 70 soon after 61A because it is a prerequisite for many upper-division courses, including EECS 126, CS 161, CS 162, CS 188 and CS 189.','Spring 2023')
hkn('COMPSCI 170','CS/170','workload','HKN\'s guide estimates 10-15 hours a week on problem sets, with weekly problem sets, one programming assignment, two midterms and a final; it recommends starting early and forming a study group.')
hkn('COMPSCI 188','CS/188','workload','HKN\'s guide estimates about 5 hours a week outside lecture and discussion; projects can be done with a partner and are described as straightforward and interesting.')
hkn('COMPSCI 188','CS/188','preparation','The guide lists CS 61A, 61B and either CS 70 or Math 55 as background, and suggests taking 188 soon after CS 70 for its probability grounding; it can be taken alongside CS 170.')
hkn('COMPSCI 189','CS/189','preparation','HKN\'s guide lists Math 53, linear algebra (Math 54, EECS 16A+16B or Math 110) and CS 70 or EECS 126 (or other discrete math and probability) as required background, strongly advises against taking 189 without them, and calls Data 100 and CS 188 beneficial.')
hkn('COMPSCI 189','CS/189','workload','The guide estimates around 10 hours a week outside class, significantly more than CS 188, with coding homework taking 10-30 hours each; it describes the course as math-heavy with less support than CS 188.')
hkn('COMPSCI 189','CS/189','sequencing','The guide says most students take 189 in junior or senior year after CS 188, and suggests EECS 127 for more depth on optimization.')
hkn('COMPSCI 161','CS/161','workload','HKN\'s guide describes the overall workload as relatively low, except for one cryptography/file-storage project that it calls notoriously difficult; projects take 12+ hours.')
hkn('COMPSCI 162','CS/162','workload','HKN\'s guide describes a large time commitment: about 20-30 hours per person per project in groups of four. It recommends pairing 162 with lighter classes and finding a compatible group early.')
hkn('COMPSCI 186','CS/186','workload','HKN\'s guide estimates 10-20 hours per project across five projects and 2-5 hours per homework, and recommends taking 186 right after 61C.')
hkn('COMPSCI 164','CS/164','workload','HKN\'s guide estimates about 15-20 hours a week, with about seven solo programming assignments.')
hkn('COMPSCI 168','CS/168','workload','HKN\'s guide calls 168 a relatively light CS class that can be paired with heavier ones and taken as early as sophomore year after 61B.')
hkn('COMPSCI 169A','CS/169','workload','HKN\'s guide says the time commitment varies significantly with your project group; the course centers on a team project rather than exams.')
hkn('COMPSCI 160','CS/160','workload','HKN\'s guide describes a relatively large time commitment with an ongoing project or design assignment at all times and heavily group-based work.')
hkn('COMPSCI 184','CS/184','workload','HKN\'s guide estimates about 10 hours per project plus 10+ hours of debugging; it advises having some C++ experience, reviewing linear algebra, and not pairing 184 with another heavy project course.')
hkn('ELENG 66','EE/16A','workload','HKN\'s guide for EECS 16A (now ELENG 66) estimates about 6 hours a week on problem sets without prior linear algebra, less with it, plus weekly labs; it suggests taking 16B the semester right after.')
hkn('ELENG 64','EE/16B','workload','HKN\'s guide for EECS 16B (now ELENG 64) describes a time commitment comparable to or slightly greater than 16A, with homework taking about 6-8 hours and more involved labs.')
hkn('EECS 126','EE/126','workload','HKN\'s guide calls EECS 126 a very high-workload course and says to expect more than 10 hours a week on homework; it strongly recommends forming a study group.')
hkn('EECS 126','EE/126','preparation','The guide lists CS 70 or another introductory probability course, plus familiarity with linear algebra, as background.')
hkn('EECS 127','EE/127','preparation','HKN\'s guide calls linear algebra at the level of EECS 16B or Math 54 essential (Math 110 even better), expects CS 70-level proof experience, and recommends taking 127 before CS 189; problem sets take 6-20 hours a week.')
add(codes=['COMPSCI 70','MATH 55'],topic='equivalence',kind='student_guide',scope='aggregate',url=H+'CS/188',title='HKN student course guide: COMPSCI 188',term='Guide last edited Summer 2020',collected='2026-12-18T01:35:00Z',
    summary='HKN\'s student guides for CS 188, CS 161 and CS 162 list CS 70 or Math 55 as acceptable background.')

add(codes=['COMPSCI 189'],topic='preparation',kind='instructor_material',scope='instructor',url='https://eecs189.org/',title='CS 189 course website',term='Fall 2026',collected='2026-12-17T23:50:00Z',
    summary='The CS 189 course site (Fall 2026) says the course assumes strong math and programming preparation: MATH 53, MATH 54 or equivalent, and COMPSCI 70 or equivalent for probability and discrete math (including conditional probability and Bayes\' rule), plus Python programming. It warns that students lacking this preparation are likely to struggle.')
json.dump(OUT,open('database/seeds/insights-2026-12-17.json','w'),indent=1,ensure_ascii=False)
print(len(OUT),'insights')
