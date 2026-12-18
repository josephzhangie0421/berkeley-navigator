import json
from types import SimpleNamespace
import pytest
from google.genai import types
from app.llm.gemini import chat
from app.models.contracts import ChatRequest,Profile
from app.settings import Settings
from app.tools.registry import ToolRunner


def reply(*calls,text=None):
    parts=[types.Part(function_call=types.FunctionCall(name=n,args=a,id=str(i))) for i,(n,a) in enumerate(calls)]
    if text:parts.append(types.Part.from_text(text=text))
    return SimpleNamespace(candidates=[SimpleNamespace(content=types.Content(role='model',parts=parts))])

ARGS={'course_code':'CS170','catalog_year':'2026-2027'}
class FakeModel:
    def __init__(self,replies):self.replies=iter(replies);self.contents=[];self.finals=[]
    async def generate(self,contents,final=False):
        self.contents.append(list(contents));self.finals.append(final);value=next(self.replies)
        if isinstance(value,Exception):raise value
        return value

async def test_reasoned_answer_keeps_only_retrieved_citations(fake_catalog):
    text=('CS 170 lists COMPSCI 61B and COMPSCI 70 [O1]. One student found the problem sets heavy [I5]. '
          'Fake [O99][I77]. My read: take it after CS 70. See https://evil.test')
    model=FakeModel([reply(('get_course',ARGS),('check_prerequisites',ARGS),('get_course_insights',{'course_codes':['CS170']})),reply(text=text)])
    result=await chat(ChatRequest(message='Should I take CS170?',catalog_year='2026-2027'),fake_catalog,Settings(),model)
    assert result.mode=='gemini' and result.tool_calls==3
    assert 'My read: take it after CS 70.' in result.message
    assert '[O1]' in result.message and '[I5]' in result.message
    assert '[O99]' not in result.message and '[I77]' not in result.message and 'evil.test' not in result.message
    assert [(c.ref,c.kind,c.label) for c in result.citations]==[('O1','official','Official catalog'),('I5','insight','Student discussion')]
    assert result.insights[0].id==5

async def test_unsupported_course_mentions_are_flagged(fake_catalog):
    model=FakeModel([reply(('get_course',ARGS)),reply(text='CS170 requires CS999 [O1].')])
    result=await chat(ChatRequest(message='CS170 prerequisites',catalog_year='2026-2027'),fake_catalog,Settings(),model)
    assert any('COMPSCI 999' in s and 'unverified' in s for s in result.limitations)
    assert not any('COMPSCI 61B' in s for s in result.limitations)

async def test_profile_reaches_model_and_evaluator(fake_catalog):
    model=FakeModel([reply(('check_prerequisites',ARGS)),reply(text='ok [O1]')])
    profile=Profile(completed_courses=['CS61B','CS70'],complete=True,major='Data Science',year='Junior',goals='ML research')
    result=await chat(ChatRequest(message='CS170?',catalog_year='2026-2027',profile=profile),fake_catalog,Settings(),model)
    sent=json.loads(model.contents[0][0].parts[0].text)['student_profile']
    assert sent['major']=='Data Science' and sent['goals']=='ML research'
    assert result.checks[0].evaluation.outcome=='satisfied'

async def test_call_limit(fake_catalog):
    model=FakeModel([reply(*[('get_course',ARGS)]*8),reply(text='Answer from what was retrieved.')])
    result=await chat(ChatRequest(message='x',catalog_year='2026-2027'),fake_catalog,Settings(max_tool_calls=2),model)
    assert result.tool_calls==2 and any('Tool-call limit' in s for s in result.limitations)
    assert model.finals[-1] is True and result.message=='Answer from what was retrieved.'

async def test_round_limit_forces_final_answer(fake_catalog):
    model=FakeModel([reply(('get_course',ARGS))]*2+[reply(('get_course',ARGS),text='Final [O1]')])
    result=await chat(ChatRequest(message='CS170',catalog_year='2026-2027'),fake_catalog,Settings(max_model_rounds=2),model)
    assert result.tool_calls==2 and model.finals==[False,False,True]
    assert result.mode=='gemini' and result.message=='Final [O1]'

async def test_empty_answer_falls_back_to_records(fake_catalog):
    model=FakeModel([reply(('get_course',ARGS)),reply(text='   ')])
    result=await chat(ChatRequest(message='CS170',catalog_year='2026-2027'),fake_catalog,Settings(),model)
    assert result.mode=='evidence-only' and result.courses

@pytest.mark.parametrize('failure',[RuntimeError('429'),TimeoutError(),ValueError('invalid response')])
async def test_error_fallback(fake_catalog,failure):
    result=await chat(ChatRequest(message='CS170',catalog_year='2026-2027'),fake_catalog,Settings(),FakeModel([failure]))
    assert result.mode=='evidence-only' and result.courses

@pytest.mark.parametrize('name,args,error',[
 ('execute_sql',{},'unknown_tool'),('get_course',{},'invalid_arguments'),
 ('get_course',{**ARGS,'sql':'DELETE'},'invalid_arguments'),
 ('get_course',{**ARGS,'catalog_year':'2025-2026'},'catalog_year_mismatch'),
 ('get_evidence',{'evidence_id':99,'catalog_year':'2026-2027'},'evidence_not_found'),
 ('check_prerequisites',{**ARGS,'profile':{'completed_courses':['CS61B','CS70']}},'invalid_arguments')])
def test_controlled_tools(fake_catalog,name,args,error):
    assert ToolRunner(fake_catalog,Profile(),'2026-2027').execute(name,args)['error']==error

async def test_malformed_call_recovery(fake_catalog):
    model=FakeModel([reply(('get_course',{})),reply(('get_course',ARGS)),reply(text='done')])
    result=await chat(ChatRequest(message='x',catalog_year='2026-2027'),fake_catalog,Settings(),model)
    assert result.tool_calls==2 and result.courses
    assert model.contents[1][-1].parts[0].function_response.response['error']=='invalid_arguments'

async def test_live_gemini():
    import os
    from app.llm.gemini import Gemini
    if os.getenv('RUN_LIVE_GEMINI')!='1':pytest.skip('Set RUN_LIVE_GEMINI=1 explicitly')
    settings=Settings()
    assert settings.gemini_api_key,'Configure a real Gemini key securely'
    model=Gemini(settings)
    try:
        response=await model.generate([types.Content(role='user',parts=[types.Part.from_text(text='Call get_course for COMPSCI 170, catalog_year 2026-2027.')])])
        assert response.function_calls
        assert response.function_calls[0].name=='get_course'
    finally:await model.close()

async def test_evidence_only_tool_result_is_not_reported_as_missing(fake_catalog):
    model=FakeModel([reply(('get_evidence',{'evidence_id':1,'catalog_year':'2026-2027'})),reply(text='done')])
    result=await chat(ChatRequest(message='Show the source',catalog_year='2026-2027'),fake_catalog,Settings(),model)
    assert result.mode=='gemini' and len(result.evidence)==1
    assert not result.courses and result.message=='done'


async def test_schedule_citations(fake_catalog):
    from app.models.contracts import Offering
    offering=Offering(id=9,term='Spring 2027',course_code='COMPSCI 170',section='001 LEC 001',instructors=['Synthetic'],
                      class_notes=[],reserved_seats=[],source_url='https://classes.berkeley.edu/content/x',collected_at='2026-12-18T00:00:00+00:00')
    fake_catalog.offerings=lambda code,term=None,limit=12:[offering] if code=='COMPSCI 170' else []
    model=FakeModel([reply(('get_class_offerings',{'course_code':'CS170','term':'Spring 2027'})),reply(text='Taught by Synthetic in Spring 2027 [S9][S4].')])
    result=await chat(ChatRequest(message='Who teaches CS170?',catalog_year='2026-2027'),fake_catalog,Settings(),model)
    assert result.message=='Taught by Synthetic in Spring 2027 [S9].'
    assert [(c.ref,c.kind,c.label) for c in result.citations]==[('S9','schedule','Class Schedule')]
    assert result.offerings[0].id==9
