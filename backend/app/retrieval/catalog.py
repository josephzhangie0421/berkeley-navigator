"""Parameterized structured SQL + PostgreSQL FTS; no LLM dependency."""
from pydantic import ValidationError
from app.models.contracts import Course, Evidence, Expression, Insight, Offering, Requirement, normalize_code

MALFORMED = {'op': 'unknown', 'reason': 'Stored rule could not be read. Check the official wording.'}


def safe_expression(value):
    """Rows can be edited by hand in the database; a malformed rule must degrade to unknown, not fail."""
    try:
        return Expression.model_validate(value).model_dump(exclude_none=True)
    except (ValidationError, TypeError, ValueError):
        return MALFORMED


class Catalog:
    def __init__(self, pool):
        self.pool = pool

    def rows(self, query, params=()):
        with self.pool.connection() as conn:
            with conn.transaction():
                conn.execute('SET TRANSACTION READ ONLY')
                conn.execute("SET LOCAL statement_timeout = '5s'")
                return conn.execute(query, params).fetchall()

    @staticmethod
    def evidence_from(row):
        return Evidence(id=row['id'], url=row['url'], title=row['title'], text=row['original_text'],
                        collected_at=row['collected_at'].isoformat(), verification_status=row['verification_status'])

    def evidence(self, evidence_id, catalog_year):
        rows = self.rows('''SELECT e.* FROM published_evidence e WHERE e.id=%s AND e.verification_status='verified'
          AND EXISTS (SELECT 1 FROM published_courses v WHERE v.catalog_year=%s AND
          (v.evidence_id=e.id OR EXISTS (SELECT 1 FROM published_requirements r WHERE r.course_version_id=v.id AND r.evidence_id=e.id)))''',
          (evidence_id, catalog_year))
        return self.evidence_from(rows[0]) if rows else None

    def hydrate(self, row):
        evidence = self.evidence(row['evidence_id'], row['catalog_year'])
        requirements = self.rows('''SELECT r.* FROM published_requirements r JOIN published_evidence e ON e.id=r.evidence_id
           WHERE r.course_version_id=%s AND e.verification_status='verified' ORDER BY r.id''', (row['id'],))
        return Course(id=row['id'],course_code=row['course_code'],title=row['title'],description=row['description'],
                      description_kind=row['description_kind'],units=row['units'],department=row['department_code'],
                      catalog_year=row['catalog_year'],revision=row['revision'],evidence=evidence,
                      requirements=[Requirement(id=r['id'],kind=r['kind'],raw_text=r['raw_text'],expression=safe_expression(r['expression']),
                                                evidence=self.evidence(r['evidence_id'],row['catalog_year'])) for r in requirements])

    def get(self, course_code, catalog_year):
        course_code = normalize_code(course_code)
        rows = self.rows('''SELECT v.* FROM published_courses v WHERE v.catalog_year=%s
          AND (v.course_code=%s OR EXISTS (SELECT 1 FROM published_aliases a WHERE a.course_version_id=v.id AND a.alias=%s))
          ORDER BY (v.course_code=%s) DESC, v.course_code LIMIT 1''',
          (catalog_year,course_code,course_code,course_code))
        return self.hydrate(rows[0]) if rows else None

    def search(self, query, catalog_year, limit=8):
        try:
            code = normalize_code(query)
        except ValueError:
            code = query.upper()
        rows = self.rows('''SELECT v.*, ts_rank_cd(v.search_document,websearch_to_tsquery('english',%s)) AS rank
           FROM published_courses v WHERE v.catalog_year=%s AND
           (v.course_code=%s OR lower(v.title)=lower(%s) OR
            EXISTS (SELECT 1 FROM published_aliases a WHERE a.course_version_id=v.id AND a.alias=%s) OR
            v.search_document @@ websearch_to_tsquery('english',%s))
           ORDER BY (v.course_code=%s) DESC, (lower(v.title)=lower(%s)) DESC, rank DESC, v.course_code LIMIT %s''',
           (query,catalog_year,code,query,code,query,code,query,limit))
        return [self.hydrate(r) for r in rows]

    def insights(self, course_codes, topic=None, limit=40):
        """Published informal knowledge for these courses or their whole subjects."""
        codes = list(dict.fromkeys(course_codes))
        subjects = list(dict.fromkeys(c.split(' ')[0] for c in codes))
        rows = self.rows('''SELECT * FROM published_insights
           WHERE (course_codes && %s::text[] OR subjects && %s::text[]) AND (%s::text IS NULL OR topic=%s)
           ORDER BY (course_codes && %s::text[]) DESC, topic, source_date DESC NULLS LAST, id LIMIT %s''',
           (codes, subjects, topic, topic, codes, limit))
        return [Insight(id=r['id'], course_codes=r['course_codes'], subjects=r['subjects'], topic=r['topic'],
                        summary=r['summary'], quote=r['quote'], source_kind=r['source_kind'], scope=r['scope'],
                        sample_size=r['sample_size'], source_url=r['source_url'], source_title=r['source_title'],
                        source_date=r['source_date'].isoformat() if r['source_date'] else None, term=r['term'],
                        collected_at=r['collected_at'].isoformat()) for r in rows]

    def alias_groups(self, catalog_year):
        """Each published course with its documented aliases (former numbers, cross-listings)."""
        rows = self.rows('''SELECT v.course_code, coalesce(array_agg(a.alias) FILTER (WHERE a.alias IS NOT NULL), '{}') AS aliases
           FROM published_courses v LEFT JOIN published_aliases a ON a.course_version_id=v.id
           WHERE v.catalog_year=%s GROUP BY v.course_code''', (catalog_year,))
        return [{r['course_code'], *r['aliases']} for r in rows]

    def offerings(self, course_code, term=None, limit=12):
        """Official Class Search offerings, newest term first."""
        rows = self.rows('''SELECT * FROM published_offerings WHERE course_code=%s AND (%s::text IS NULL OR term=%s)
           ORDER BY split_part(term,' ',2)::int DESC, CASE split_part(term,' ',1) WHEN 'Fall' THEN 3 WHEN 'Summer' THEN 2 ELSE 1 END DESC,
           section LIMIT %s''', (course_code, term, term, limit))
        return [Offering(id=r['id'], term=r['term'], course_code=r['course_code'], section=r['section'], instructors=r['instructors'],
                         days=r['days'], meeting_time=r['meeting_time'], instruction_mode=r['instruction_mode'],
                         hours_workload=r['hours_workload'], class_notes=r['class_notes'], requisites=r['requisites'],
                         reserved_seats=r['reserved_seats'], source_url=r['source_url'],
                         collected_at=r['collected_at'].isoformat()) for r in rows]
