-- Published rows can be corrected directly (e.g. in the Supabase table editor).
-- Every UPDATE/DELETE on catalog tables is recorded in edit_history with the old and new row,
-- so earlier values can always be recovered.

DROP TRIGGER IF EXISTS protect_version ON course_versions;
DROP TRIGGER IF EXISTS protect_rule ON requirement_versions;
DROP TRIGGER IF EXISTS protect_alias ON course_aliases;
DROP TRIGGER IF EXISTS protect_evidence ON evidence;
DROP TRIGGER IF EXISTS protect_course ON courses;
DROP FUNCTION IF EXISTS protect_publication();
DROP FUNCTION IF EXISTS protect_course_identity();

-- Kept: a version cannot become published unless its evidence is verified.
CREATE FUNCTION require_verified_evidence() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.status='published' AND NOT EXISTS (
   SELECT 1 FROM evidence WHERE id=NEW.evidence_id AND verification_status='verified') THEN
  RAISE EXCEPTION 'Publication requires verified evidence';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER require_verified_evidence BEFORE INSERT OR UPDATE ON course_versions
 FOR EACH ROW EXECUTE FUNCTION require_verified_evidence();

CREATE TABLE edit_history (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 table_name text NOT NULL,
 operation text NOT NULL CHECK (operation IN ('UPDATE','DELETE')),
 old_row jsonb NOT NULL,
 new_row jsonb,
 changed_by text NOT NULL DEFAULT current_user,
 changed_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX edit_history_lookup ON edit_history(table_name, changed_at DESC);

CREATE FUNCTION record_edit() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE old_json jsonb := to_jsonb(OLD);
        new_json jsonb := CASE WHEN TG_OP='UPDATE' THEN to_jsonb(NEW) END;
BEGIN
 -- search_document is generated from title/description; leave it out of the log.
 old_json := old_json - 'search_document';
 new_json := new_json - 'search_document';
 IF TG_OP='UPDATE' AND old_json=new_json THEN RETURN NEW; END IF;
 -- The publish step itself (draft -> published) is not a correction.
 IF TG_TABLE_NAME='course_versions' AND old_json->>'status'='draft' THEN
  IF TG_OP='DELETE' THEN RETURN OLD; END IF;
  RETURN NEW;
 END IF;
 INSERT INTO edit_history(table_name,operation,old_row,new_row) VALUES(TG_TABLE_NAME,TG_OP,old_json,new_json);
 IF TG_OP='DELETE' THEN RETURN OLD; END IF;
 RETURN NEW;
END $$;

CREATE TRIGGER history_courses AFTER UPDATE OR DELETE ON courses FOR EACH ROW EXECUTE FUNCTION record_edit();
CREATE TRIGGER history_versions AFTER UPDATE OR DELETE ON course_versions FOR EACH ROW EXECUTE FUNCTION record_edit();
CREATE TRIGGER history_requirements AFTER UPDATE OR DELETE ON requirement_versions FOR EACH ROW EXECUTE FUNCTION record_edit();
CREATE TRIGGER history_aliases AFTER UPDATE OR DELETE ON course_aliases FOR EACH ROW EXECUTE FUNCTION record_edit();
CREATE TRIGGER history_evidence AFTER UPDATE OR DELETE ON evidence FOR EACH ROW EXECUTE FUNCTION record_edit();

REVOKE ALL ON edit_history FROM PUBLIC;
