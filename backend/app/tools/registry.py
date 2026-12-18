from pydantic import ValidationError
from app.models.contracts import CourseArgs, SearchArgs, EvidenceArgs, InsightArgs, OfferingArgs, CheckResult, Expression, Profile
from app.services.prerequisites import evaluate

SCHEMAS = {'get_course': CourseArgs, 'search_courses': SearchArgs,
           'check_prerequisites': CourseArgs, 'get_evidence': EvidenceArgs,
           'get_course_insights': InsightArgs, 'get_class_offerings': OfferingArgs}
DESCRIPTIONS = {
 'get_course': 'Look up an approved published course by its code and catalog year.',
 'search_courses': 'Search approved course codes, titles and topics using PostgreSQL full-text search.',
 'check_prerequisites': 'Evaluate published prerequisite rules against the current student profile. The server owns the profile; never supply or change it.',
 'get_evidence': 'Retrieve verified evidence linked to published facts for a catalog year.',
 'get_class_offerings': ('Official Berkeley Class Search data for a course by term: whether it is scheduled, instructors, '
     'meeting days and times, official weekly workload, class notes (including enforcement notes), enrollment requisites '
     'such as major restrictions, and reserved-seat rules. Optional term like "Spring 2027". Not live seat availability.'),
 'get_course_insights': ('Retrieve informal and practical knowledge for courses: student discussions, course evaluations, '
     'grade distributions, student course guides, instructor syllabi and department enrollment policy. '
     'Use for preparation, workload, difficulty, sequencing, instructors and whether prerequisites are enforced. '
     'Optional topic: enforcement, preparation, workload, difficulty, grades, teaching, sequencing, equivalence, experience.')}


class ToolRunner:
    def __init__(self, catalog, profile: Profile, catalog_year: str):
        self.catalog, self.profile, self.catalog_year = catalog, profile, catalog_year
        self._expanded = None
        self.courses, self.checks, self.evidence, self.insights, self.offerings = {}, {}, {}, {}, {}

    def remember(self, course):
        self.courses[course.course_code] = course
        self.evidence[course.evidence.id] = course.evidence
        for requirement in course.requirements:
            self.evidence[requirement.evidence.id] = requirement.evidence

    def evaluation_profile(self):
        """The student's courses plus documented aliases, so a renamed or cross-listed course counts."""
        if self._expanded is None:
            completed = set(self.profile.completed_courses)
            try:
                groups = self.catalog.alias_groups(self.catalog_year) if hasattr(self.catalog, 'alias_groups') else []
            except Exception:
                groups = []
            for group in groups:
                if completed & group:
                    completed |= group
            self._expanded = self.profile.model_copy(update={'completed_courses': sorted(completed)})
        return self._expanded

    def execute(self, name, arguments):
        if name not in SCHEMAS:
            return {'error': 'unknown_tool'}
        try:
            args = SCHEMAS[name].model_validate(arguments)
        except (ValidationError, TypeError, ValueError):
            return {'error': 'invalid_arguments', 'message': 'Arguments must match the declared tool schema.'}
        if getattr(args, 'catalog_year', self.catalog_year) != self.catalog_year:
            return {'error': 'catalog_year_mismatch'}
        if name == 'search_courses':
            courses = self.catalog.search(args.query,args.catalog_year,args.limit)
            for c in courses:
                self.remember(c)
            return {'courses': [c.model_dump(mode='json') for c in courses]}
        if name == 'get_course_insights':
            items = self.catalog.insights(args.course_codes, args.topic)
            for item in items:
                self.insights[item.id] = item
            return {'insights': [i.model_dump(mode='json') for i in items],
                    'note': 'Informal knowledge. Cite as I<id>. Never present it as an official requirement.'}
        if name == 'get_class_offerings':
            items = self.catalog.offerings(args.course_code, args.term) if hasattr(self.catalog, 'offerings') else []
            for item in items:
                self.offerings[item.id] = item
            return {'offerings': [o.model_dump(mode='json') for o in items],
                    'note': ('Official schedule snapshot; cite as S<id>. No live seat counts. '
                             'If no offering is listed for a term, say it is not on the schedule data we have.')}
        if name == 'get_evidence':
            evidence = self.catalog.evidence(args.evidence_id,args.catalog_year)
            if not evidence:
                return {'error':'evidence_not_found'}
            self.evidence[evidence.id] = evidence
            return evidence.model_dump(mode='json')
        course = self.catalog.get(args.course_code,args.catalog_year)
        if not course:
            return {'error':'course_not_found', 'message':'No published course is available for this catalog year.'}
        self.remember(course)
        if name == 'get_course':
            return course.model_dump(mode='json')
        requirements = [r for r in course.requirements if r.kind == 'prerequisite']
        if len(requirements) == 1:
            expression = requirements[0].expression
        else:
            expression = Expression(op='all',items=[r.expression for r in requirements]) if requirements else None
        enforcement = self.catalog.insights([course.course_code],'enforcement')
        for item in enforcement:
            self.insights[item.id] = item
        check = CheckResult(course_code=course.course_code,catalog_year=args.catalog_year,
                            evaluation=evaluate(expression,self.evaluation_profile()),requirements=requirements,enforcement=enforcement)
        self.checks[course.course_code] = check
        return check.model_dump(mode='json')
