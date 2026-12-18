"""Term-specific class offerings from Berkeley Class Search (official schedule).
No live enrollment counts are stored: this is schedule and rules data, not seat monitoring."""
import re
from datetime import datetime
from urllib.parse import urlparse
from pydantic import Field, field_validator
from psycopg.types.json import Jsonb
from app.models.contracts import StrictModel, normalize_code
from app.services.ingestion import digest


class ReservedSeat(StrictModel):
    group: str = Field(min_length=1, max_length=400)
    seats: int = Field(ge=0)
    end: str | None = None


class OfferingCandidate(StrictModel):
    url: str
    term: str = Field(pattern=r'^(Spring|Summer|Fall) \d{4}$')
    course_code: str
    section: str = Field(min_length=1, max_length=40)
    instructors: list[str] = Field(default_factory=list, max_length=20)
    days: str | None = None
    time: str | None = None
    instruction_mode: str | None = None
    hours_workload: str | None = None
    class_notes: list[str] = Field(default_factory=list, max_length=40)
    requisites: str | None = None
    reserved_seats: list[ReservedSeat] = Field(default_factory=list, max_length=40)
    collected_at: datetime

    @field_validator('course_code')
    @classmethod
    def code(cls, value):
        return normalize_code(value)

    @field_validator('url')
    @classmethod
    def class_search(cls, value):
        p = urlparse(value)
        if p.scheme != 'https' or p.hostname != 'classes.berkeley.edu':
            raise ValueError('Offerings must come from https://classes.berkeley.edu')
        return value

    @field_validator('hours_workload')
    @classmethod
    def workload_only(cls, value):
        # Past-term pages append final-exam details to the workload block; keep the workload sentence only.
        return re.split(r'\nFINAL EXAM', value)[0].strip() if value else value

    @field_validator('collected_at')
    @classmethod
    def timezone(cls, value):
        if value.tzinfo is None:
            raise ValueError('Collection timestamp requires timezone')
        return value


def publish_offerings(conn, offerings, reviewer):
    if not reviewer.strip():
        raise ValueError('Reviewer required')
    added = skipped = 0
    with conn.transaction():
        for o in offerings:
            payload = o.model_dump(mode='json')
            row = conn.execute('''INSERT INTO class_offerings(term,course_code,section,instructors,days,meeting_time,instruction_mode,
                hours_workload,class_notes,requisites,reserved_seats,source_url,collected_at,content_hash,status,reviewed_by,reviewed_at)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'published',%s,now())
                ON CONFLICT DO NOTHING RETURNING id''',
                (o.term, o.course_code, o.section, o.instructors, o.days, o.time, o.instruction_mode, o.hours_workload,
                 o.class_notes, o.requisites, Jsonb(payload['reserved_seats']), o.url, o.collected_at, digest(payload),
                 reviewer)).fetchone()
            if row: added += 1
            else: skipped += 1
    return added, skipped
