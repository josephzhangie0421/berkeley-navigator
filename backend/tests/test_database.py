import json
import copy
import pytest
import psycopg
from app.retrieval.catalog import Catalog
from app.services.ingestion import Candidate,stage,publish
from app.models.contracts import Profile
from app.tools.registry import ToolRunner

pytestmark=pytest.mark.integration


def approve(conn,candidate):
    cid=stage(conn,candidate)
    return publish(conn,cid,'test reviewer',candidate.course_code)


def test_published_vs_pending_and_evidence(database,candidate):
    conn,pool,_=database;repo=Catalog(pool)
    cid=stage(conn,candidate)
    assert repo.search('algorithms','2026-2027')==[]
    assert repo.get('COMPSCI 170','2026-2027') is None
    vid=publish(conn,cid,'test reviewer','CS170')
    course=repo.get('COMPSCI 170','2026-2027')
    assert course.id==vid and course.requirements[0].raw_text==candidate.requirements[0].raw_text
    assert repo.get('CS 170','2026-2027').id==vid
    assert repo.evidence(course.evidence.id,'2026-2027').text==candidate.source.text
    assert repo.evidence(course.evidence.id,'2025-2026') is None
    assert repo.search("'); DELETE FROM courses; --",'2026-2027')==[]


def test_full_text_title_and_code(database,candidate):
    conn,pool,_=database;approve(conn,candidate);repo=Catalog(pool)
    for query in ['algorithm','machine learning','Test Algorithms','CS170','COMPSCI 170']:
        assert repo.search(query,'2026-2027')[0].course_code=='COMPSCI 170'
    assert repo.search('oceanography','2026-2027')==[]


def test_historical_versions_and_latest_published(database,candidate):
    conn,pool,_=database;repo=Catalog(pool)
    first=approve(conn,candidate)
    modified=candidate.model_copy(deep=True);modified.title='Updated Algorithms'
    stage(conn,modified)
    assert repo.get('COMPSCI 170','2026-2027').id==first
    second=approve(conn,modified)
    assert repo.get('COMPSCI 170','2026-2027').id==second
    assert conn.execute('SELECT title FROM course_versions WHERE id=%s',(first,)).fetchone()['title']=='Test Algorithms'
    modified.catalog_year='2025-2026';oldyear=approve(conn,modified)
    assert repo.get('COMPSCI 170','2025-2026').id==oldyear
    assert repo.get('COMPSCI 170','2026-2027').id==second


def test_direct_edits_are_recorded(database,candidate):
    conn,pool,_=database;vid=approve(conn,candidate);repo=Catalog(pool)
    conn.execute('UPDATE course_versions SET title=%s WHERE id=%s',('Corrected Algorithms',vid))
    assert repo.get('COMPSCI 170','2026-2027').title=='Corrected Algorithms'
    assert repo.search('Corrected','2026-2027')[0].id==vid
    rule=conn.execute('SELECT id FROM requirement_versions WHERE course_version_id=%s',(vid,)).fetchone()['id']
    conn.execute('UPDATE requirement_versions SET raw_text=%s WHERE id=%s',('COMPSCI 61B.',rule))
    conn.execute('DELETE FROM course_aliases WHERE course_version_id=%s',(vid,))
    rows=conn.execute('SELECT table_name,operation,old_row,new_row FROM edit_history ORDER BY id').fetchall()
    assert [(r['table_name'],r['operation']) for r in rows]==[
        ('course_versions','UPDATE'),('requirement_versions','UPDATE'),('course_aliases','DELETE')]
    assert rows[0]['old_row']['title']=='Test Algorithms' and rows[0]['new_row']['title']=='Corrected Algorithms'
    assert 'search_document' not in rows[0]['old_row']
    assert rows[2]['new_row'] is None and rows[2]['old_row']['alias']=='COMPSCI 170'


def test_no_op_update_not_recorded(database,candidate):
    conn,pool,_=database;vid=approve(conn,candidate)
    conn.execute('UPDATE course_versions SET title=title WHERE id=%s',(vid,))
    assert conn.execute('SELECT count(*) AS n FROM edit_history').fetchone()['n']==0


def test_unverifying_evidence_hides_course(database,candidate):
    conn,pool,_=database;approve(conn,candidate);repo=Catalog(pool)
    eid=repo.get('COMPSCI 170','2026-2027').evidence.id
    conn.execute("UPDATE evidence SET verification_status='stale' WHERE id=%s",(eid,))
    assert repo.get('COMPSCI 170','2026-2027') is None


def test_malformed_edited_rule_degrades_to_unknown(database,candidate):
    import importlib.util
    from pathlib import Path
    from psycopg.types.json import Jsonb
    conn,pool,_=database;vid=approve(conn,candidate)
    conn.execute('UPDATE requirement_versions SET expression=%s WHERE course_version_id=%s',(Jsonb({'op':'all','items':[]}),vid))
    course=Catalog(pool).get('COMPSCI 170','2026-2027')
    assert course.requirements[0].expression.op=='unknown'
    result=ToolRunner(Catalog(pool),Profile(completed_courses=['CS61B','CS70'],complete=True),'2026-2027').execute(
        'check_prerequisites',{'course_code':'CS170','catalog_year':'2026-2027'})
    assert result['evaluation']['outcome']=='unknown'
    spec=importlib.util.spec_from_file_location('manage',Path(__file__).resolve().parents[2]/'scripts/manage.py')
    manage=importlib.util.module_from_spec(spec);spec.loader.exec_module(manage)
    assert len(manage.check(conn))==1


def test_atomic_publication_and_idempotent_staging(database,candidate):
    conn,pool,_=database
    cid=stage(conn,candidate)
    assert stage(conn,candidate)==cid
    with pytest.raises(ValueError):publish(conn,cid,'reviewer','CS999')
    assert conn.execute('SELECT count(*) AS n FROM course_versions').fetchone()['n']==0
    assert conn.execute('SELECT status FROM ingestion_candidates WHERE id=%s',(cid,)).fetchone()['status']=='pending'


def test_missing_rule_unknown(database,candidate):
    conn,pool,_=database;candidate.requirements=[];approve(conn,candidate)
    result=ToolRunner(Catalog(pool),Profile(complete=True),'2026-2027').execute('check_prerequisites',{'course_code':'CS170','catalog_year':'2026-2027'})
    assert result['evaluation']['outcome']=='unknown'


def test_unlinked_evidence_not_exposed(database,candidate):
    conn,pool,_=database
    row=conn.execute("INSERT INTO evidence(url,title,original_text,collected_at,content_hash,verification_status) VALUES('https://example.berkeley.edu/test','fixture','test',now(),'hash','verified') RETURNING id").fetchone()
    assert Catalog(pool).evidence(row['id'],'2026-2027') is None


def test_publication_needs_verified_evidence(database,candidate):
    conn,pool,_=database
    conn.execute("INSERT INTO departments(code,name) VALUES('TEST','TEST')")
    cid=conn.execute("INSERT INTO courses(course_code,department_code) VALUES('TEST 1','TEST') RETURNING id").fetchone()['id']
    eid=conn.execute("INSERT INTO evidence(url,title,original_text,collected_at,content_hash,verification_status) VALUES('https://example.berkeley.edu/test','fixture','test',now(),'hash','unverified') RETURNING id").fetchone()['id']
    with pytest.raises(psycopg.Error):
        with conn.transaction():
            conn.execute("INSERT INTO course_versions(course_id,catalog_year,revision,title,description,units,description_kind,evidence_id,status,reviewed_by,reviewed_at,published_at) VALUES(%s,'2026-2027',1,'Test','','4','verbatim',%s,'published','test',now(),now())",(cid,eid))


def test_migrations_are_idempotent(database):
    import importlib.util
    from pathlib import Path
    conn,pool,schema=database
    spec=importlib.util.spec_from_file_location('manage',Path(__file__).resolve().parents[2]/'scripts/manage.py')
    manage=importlib.util.module_from_spec(spec);spec.loader.exec_module(manage)
    manage.migrate(conn,schema)
    expected=len(list((Path(__file__).resolve().parents[2]/'database/migrations').glob('*.sql')))
    assert conn.execute('SELECT count(*) AS n FROM schema_migrations').fetchone()['n']==expected==3


def test_reader_views_exclude_drafts(database,candidate):
    conn,pool,_=database
    stage(conn,candidate)
    for view in ['published_courses','published_requirements','published_aliases','published_evidence']:
        from psycopg import sql
        assert conn.execute(sql.SQL('SELECT count(*) AS n FROM {}').format(sql.Identifier(view))).fetchone()['n']==0
    approve(conn,candidate)
    assert conn.execute('SELECT count(*) AS n FROM published_requirements').fetchone()['n']==1


def insight(**over):
    from app.services.insights import InsightCandidate
    base={'course_codes':['CS170'],'topic':'workload','summary':'Synthetic: one student found it heavy.',
          'source_kind':'student_discussion','scope':'individual','source_url':'https://example.org/t/1',
          'source_title':'Synthetic thread','source_date':'2026-02-01','collected_at':'2026-12-17T00:00:00Z'}
    return InsightCandidate.model_validate({**base,**over})


def test_insights_publish_retrieve_and_enforcement(database,candidate):
    from app.services.insights import publish_insights
    conn,pool,_=database;approve(conn,candidate);repo=Catalog(pool)
    items=[insight(),insight(subjects=['CS'],course_codes=[],topic='enforcement',source_kind='department_policy',
                           scope='department',summary='Synthetic: CS prerequisites are generally not enforced.',
                           source_url='https://eecs.berkeley.edu/x')]
    assert publish_insights(conn,items,'Claude (AI)')==(2,0)
    assert publish_insights(conn,items,'Claude (AI)')==(0,2)
    found=repo.insights(['COMPSCI 170'])
    assert {i.topic for i in found}=={'workload','enforcement'} and found[0].course_codes==['COMPSCI 170']
    assert [i.topic for i in repo.insights(['COMPSCI 61A'])]==['enforcement']   # subject-level policy applies
    assert repo.insights(['MATH 53'])==[]
    result=ToolRunner(repo,Profile(),'2026-2027').execute('check_prerequisites',{'course_code':'CS170','catalog_year':'2026-2027'})
    assert [e['topic'] for e in result['enforcement']]==['enforcement']
    conn.execute("UPDATE course_insights SET status='hidden' WHERE topic='workload'")
    assert [i.topic for i in repo.insights(['COMPSCI 170'])]==['enforcement']
    assert conn.execute("SELECT count(*) AS n FROM edit_history WHERE table_name='course_insights'").fetchone()['n']==1


def test_insight_validation():
    import pytest
    from pydantic import ValidationError
    with pytest.raises(ValidationError):insight(course_codes=[],subjects=[])
    with pytest.raises(ValidationError):insight(source_url='http://example.org')
    with pytest.raises(ValidationError):insight(scope='individual',sample_size=40)
    assert insight(subjects=['stat']).subjects==['STAT']


def test_documented_aliases_count_for_prerequisites(database,candidate):
    conn,pool,_=database
    renamed=candidate.model_copy(deep=True);renamed.course_code='COMPSCI 70';renamed.aliases=['MATH 55X'];renamed.requirements=[]
    approve(conn,candidate);approve(conn,renamed)
    runner=ToolRunner(Catalog(pool),Profile(completed_courses=['CS61B','MATH55X'],complete=True),'2026-2027')
    result=runner.execute('check_prerequisites',{'course_code':'CS170','catalog_year':'2026-2027'})
    assert result['evaluation']['outcome']=='satisfied'
    assert runner.profile.completed_courses==['COMPSCI 61B','MATH 55X']   # the student's own list is unchanged


def test_offerings_publish_and_retrieve(database):
    import pytest
    from pydantic import ValidationError
    from app.services.offerings import OfferingCandidate, publish_offerings
    conn,pool,_=database;repo=Catalog(pool)
    base={'url':'https://classes.berkeley.edu/content/2027-spring-compsci-170-001-lec-001','term':'Spring 2027','course_code':'CS170',
          'section':'001 LEC 001','instructors':['Synthetic Instructor'],'days':'Tu, Th','time':'02:00 pm - 03:29 pm',
          'hours_workload':'8 hours of outside work hours per week.\nFINAL EXAM\n WED','class_notes':['Prerequisites are no longer enforced.'],
          'requisites':'Undergraduate Students: synthetic','reserved_seats':[{'group':'Synthetic majors','seats':10,'end':'Jan 10, 2027'}],
          'collected_at':'2026-12-18T01:52:01Z'}
    older={**base,'term':'Fall 2026','url':'https://classes.berkeley.edu/content/2026-fall-compsci-170-001-lec-001'}
    items=[OfferingCandidate.model_validate(base),OfferingCandidate.model_validate(older)]
    assert publish_offerings(conn,items,'Claude (AI)')==(2,0) and publish_offerings(conn,items,'Claude (AI)')==(0,2)
    found=repo.offerings('COMPSCI 170')
    assert [o.term for o in found]==['Spring 2027','Fall 2026']
    assert found[0].hours_workload=='8 hours of outside work hours per week.'
    assert found[0].reserved_seats[0]['seats']==10 and 'open' not in json.dumps(found[0].model_dump()).lower().replace('no longer','')
    assert [o.term for o in repo.offerings('COMPSCI 170','Fall 2026')]==['Fall 2026']
    with pytest.raises(ValidationError):OfferingCandidate.model_validate({**base,'url':'https://example.org/x'})
