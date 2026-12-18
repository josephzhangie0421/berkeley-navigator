"""Curated informal knowledge (student experience, evaluations, grade data, instructor material,
department policy). Reviewed and published with the same AI-review workflow as catalog data."""
from datetime import date, datetime
from typing import Literal
from urllib.parse import urlparse
from pydantic import Field, field_validator, model_validator
from app.models.contracts import StrictModel, normalize_code
from app.services.ingestion import digest

Topic = Literal['enforcement', 'preparation', 'workload', 'difficulty', 'grades', 'teaching',
                'sequencing', 'equivalence', 'experience', 'other']
SourceKind = Literal['student_discussion', 'course_evaluation', 'grade_data', 'student_guide',
                     'instructor_material', 'department_policy']
Scope = Literal['individual', 'aggregate', 'instructor', 'department']


class InsightCandidate(StrictModel):
    course_codes: list[str] = Field(default_factory=list, max_length=40)
    subjects: list[str] = Field(default_factory=list, max_length=10)
    topic: Topic
    summary: str = Field(min_length=1, max_length=1200)
    quote: str | None = Field(default=None, max_length=300)
    source_kind: SourceKind
    scope: Scope
    sample_size: int | None = Field(default=None, gt=0)
    source_url: str
    source_title: str = Field(min_length=1, max_length=300)
    source_date: date | None = None
    term: str | None = Field(default=None, max_length=40)
    collected_at: datetime

    @field_validator('course_codes')
    @classmethod
    def codes(cls, values):
        return list(dict.fromkeys(normalize_code(v) for v in values))

    @field_validator('subjects')
    @classmethod
    def subject_codes(cls, values):
        return list(dict.fromkeys(normalize_code(v + ' 1').split(' ')[0] for v in values))

    @field_validator('source_url')
    @classmethod
    def https(cls, value):
        p = urlparse(value)
        if p.scheme != 'https' or not p.hostname or p.username or p.password:
            raise ValueError('Insight sources must be HTTPS URLs')
        return value

    @field_validator('collected_at')
    @classmethod
    def timezone(cls, value):
        if value.tzinfo is None:
            raise ValueError('Collection timestamp requires timezone')
        return value

    @model_validator(mode='after')
    def consistent(self):
        if not self.course_codes and not self.subjects:
            raise ValueError('An insight must name at least one course or subject')
        if self.scope == 'individual' and self.sample_size not in (None, 1):
            raise ValueError('An individual experience has no sample size above 1')
        return self


def publish_insights(conn, insights, reviewer):
    """Insert new insights as published. Idempotent by content hash; returns (added, skipped)."""
    if not reviewer.strip():
        raise ValueError('Reviewer required')
    added = skipped = 0
    with conn.transaction():
        for item in insights:
            payload = item.model_dump(mode='json')
            row = conn.execute('''INSERT INTO course_insights(course_codes,subjects,topic,summary,quote,source_kind,scope,
                sample_size,source_url,source_title,source_date,term,collected_at,content_hash,status,reviewed_by,reviewed_at)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'published',%s,now())
                ON CONFLICT(content_hash) DO NOTHING RETURNING id''',
                (item.course_codes, item.subjects, item.topic, item.summary, item.quote, item.source_kind, item.scope,
                 item.sample_size, item.source_url, item.source_title, item.source_date, item.term, item.collected_at,
                 digest(payload), reviewer)).fetchone()
            if row: added += 1
            else: skipped += 1
    return added, skipped
