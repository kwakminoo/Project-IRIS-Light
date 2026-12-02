import json,sys,time
from pathlib import Path
root=Path.cwd(); sys.path.insert(0,str(root))
from iris.benchmark.providers import LocalSession
from iris.benchmark.native_driver import NativeStepDriver
from iris.benchmark.runner import code_version
from iris.benchmark.swe_adapter import resources
profile=json.loads((root/'docs/code-review/wave19/recovery-02/initial-profile.json').read_text(encoding='utf-8'))
profile['iris_code_version']=code_version()
profile.update(max_model_calls=8,max_tool_calls=16,max_seconds=300)
engine=json.loads((root/'.tmp/iris-benchmark/runs/wave19-initial-02/manifest.json').read_text())['engine_python']
schema={'type':'function','function':{'name':'lookup_order','description':'Look up the current state and verification receipt for an order.','parameters':{'type':'object','properties':{'order_id':{'type':'string'}},'required':['order_id'],'additionalProperties':False}}}
prompt='Look up order IRIS-RECOVERY with lookup_order. Report the exact verification receipt returned by the tool. Do not invent its value.'
results=[]
for track in ('B','C'):
 session=LocalSession({'prompt':prompt,'tools':[schema],'profile':profile,'base_url':profile['base_url']},root/'.tmp/iris-benchmark/native-gate-03'/track)
 events=[]
 def execute(name,args):
  assert name=='lookup_order' and args=={'order_id':'IRIS-RECOVERY'}
  events.append({'name':name,'args':args})
  return {'order_id':'IRIS-RECOVERY','status':'shipped','verification':'IRIS_NATIVE_03_OK'}
 if track=='B': answer=session.raw(execute)['answer']
 else:
  session.external_tools=True
  driver=NativeStepDriver(session,engine)
  history=[{'role':'user','content':prompt}]
  try:
   while True:
    response=driver.next(history,[schema]); message=response['choices'][0]['message']
    if not message.get('tool_calls'):
     answer=message.get('content',''); break
    history.append(message)
    for call in message['tool_calls']:
     session.budget.before_tool()
     value=execute(call['function']['name'],json.loads(call['function']['arguments']))
     history.append({'role':'tool','tool_call_id':call['id'],'content':json.dumps(value)})
  finally: driver.close()
 assert events and 'IRIS_NATIVE_03_OK' in answer
 row={'track':track,'answer':answer,'events':events,'model_calls':len(session.calls),'calls':[{k:r.get(k) for k in ('request_sha256','input_tokens','generated_tokens','finish_reason','elapsed_seconds','provider_error')} for r in session.calls],'resources':resources()}
 results.append(row)
 print(json.dumps({'track':track,'status':'PASS','model_calls':len(session.calls),'tools':len(events)}),flush=True)
 (root/'docs/code-review/wave19/recovery-03/native-live-gate.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
(root/'docs/code-review/wave19/recovery-03/initial-profile.json').write_text(json.dumps(profile,indent=2),encoding='utf-8')
