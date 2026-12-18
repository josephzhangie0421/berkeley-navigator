-- Informal and practical academic knowledge: student experience, course evaluations, grade data,
-- instructor material and department enrollment policy. Kept apart from official catalog evidence.
CREATE TABLE course_insights (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 course_codes text[] NOT NULL DEFAULT '{}',   -- normalized codes this applies to
 subjects text[] NOT NULL DEFAULT '{}',       -- whole-subject applicability, e.g. {COMPSCI}
 topic text NOT NULL CHECK (topic IN ('enforcement','preparation','workload','difficulty','grades',
   'teaching','sequencing','equivalence','experience','other')),
 summary text NOT NULL CHECK (length(summary) BETWEEN 1 AND 1200),   -- paraphrase, not a copy
 quote text CHECK (quote IS NULL OR length(quote) <= 300),
 source_kind text NOT NULL CHECK (source_kind IN ('student_discussion','course_evaluation','grade_data',
   'student_guide','instructor_material','department_policy')),
 scope text NOT NULL CHECK (scope IN ('individual','aggregate','instructor','department')),
 sample_size integer CHECK (sample_size IS NULL OR sample_size > 0),
 source_url text NOT NULL CHECK (source_url ~ '^https://'),
 source_title text NOT NULL,
 source_date date,          -- when the source was posted or last edited, if known
 term text,                 -- semester it describes, if known
 collected_at timestamptz NOT NULL,
 content_hash text NOT NULL UNIQUE,
 status text NOT NULL DEFAULT 'published' CHECK (status IN ('draft','published','hidden')),
 reviewed_by text,
 reviewed_at timestamptz,
 CHECK (cardinality(course_codes) + cardinality(subjects) > 0)
);
CREATE INDEX course_insights_codes ON course_insights USING gin(course_codes);
CREATE INDEX course_insights_subjects ON course_insights USING gin(subjects);

CREATE VIEW published_insights AS SELECT * FROM course_insights WHERE status='published';

CREATE TRIGGER history_insights AFTER UPDATE OR DELETE ON course_insights FOR EACH ROW EXECUTE FUNCTION record_edit();
REVOKE ALL ON course_insights FROM PUBLIC;

DO $$
BEGIN
 IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='navigator_reader') THEN
  EXECUTE 'GRANT SELECT ON published_insights TO navigator_reader';
 END IF;
END $$;

-- Term-specific class offerings from Berkeley Class Search (classes.berkeley.edu): official schedule data.
-- Stores instructors, meeting pattern, workload, class notes, requisites and reserved-seat rules.
-- Deliberately no live enrollment counts (open seats, enrolled, waitlist): this is not seat monitoring.
CREATE TABLE class_offerings (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 term text NOT NULL CHECK (term ~ '^(Spring|Summer|Fall) \d{4}$'),
 course_code text NOT NULL,
 section text NOT NULL,
 instructors text[] NOT NULL DEFAULT '{}',
 days text, meeting_time text, instruction_mode text,
 hours_workload text,
 class_notes text[] NOT NULL DEFAULT '{}',
 requisites text,
 reserved_seats jsonb NOT NULL DEFAULT '[]' CHECK (jsonb_typeof(reserved_seats)='array'),
 source_url text NOT NULL CHECK (source_url ~ '^https://classes\.berkeley\.edu/'),
 collected_at timestamptz NOT NULL,
 content_hash text NOT NULL UNIQUE,
 status text NOT NULL DEFAULT 'published' CHECK (status IN ('draft','published','hidden')),
 reviewed_by text, reviewed_at timestamptz,
 UNIQUE (term, course_code, section, collected_at)
);
CREATE INDEX class_offerings_course ON class_offerings(course_code, term);
-- Latest snapshot per term/course/section.
CREATE VIEW published_offerings AS
 SELECT DISTINCT ON (term, course_code, section) * FROM class_offerings WHERE status='published'
 ORDER BY term, course_code, section, collected_at DESC;
CREATE TRIGGER history_offerings AFTER UPDATE OR DELETE ON class_offerings FOR EACH ROW EXECUTE FUNCTION record_edit();
REVOKE ALL ON class_offerings FROM PUBLIC;
DO $$
BEGIN
 IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='navigator_reader') THEN
  EXECUTE 'GRANT SELECT ON published_offerings TO navigator_reader';
 END IF;
END $$;
