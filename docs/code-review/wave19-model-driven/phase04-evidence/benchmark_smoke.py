import json
from pathlib import Path
from iris.benchmark.providers import LocalSession
from iris.engine._home import engine_python
from iris.infrastructure.agent_runtime import iris_agent_home

out=Path('.tmp/wave19-phase04/benchmark-smoke').resolve()
out.mkdir(parents=True,exist_ok=True)
profile=json.loads(Path('docs/code-review/wave19-revalidation/phase02-recovery/profile.json').read_text(encoding='utf-8'))
profile.update(max_model_calls=8,max_tool_calls=8,max_seconds=300,max_total_generation_tokens=65536)
tools=[{'type':'function','function':{'name':'lookup_nonce','description':'Read the current nonce from the isolated fixture.', 'parameters':{'type':'object','properties':{},'additionalProperties':False}}}]
session=LocalSession({'prompt':'Read the current fixture nonce and reply with that exact value.', 'tools':tools,'profile':profile,'base_url':'http://127.0.0.1:11437'},out)
executions=[]
def execute(name,args):
 assert name=='lookup_nonce' and args=={}
 executions.append({'name':name,'args':args,'result':{'nonce':'ENTRY-8621'}})
 return {'nonce':'ENTRY-8621'}
try:
 result=session.iris(engine_python(iris_agent_home()),execute)
 assert executions and 'ENTRY-8621' in result['answer'], result
 result['status']='PASS'
finally:
 Path('docs/code-review/wave19-model-driven/phase04-evidence/benchmark-smoke.json').write_text(json.dumps({'result':locals().get('result'), 'calls':session.calls,'tool_calls':session.tool_calls,'executions':executions,'profile':profile,'training_eligible':False},ensure_ascii=False,indent=2),encoding='utf-8')
print(result,flush=True)
