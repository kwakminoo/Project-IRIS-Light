"""Focused real-model search/range retrieval; no source action can be re-executed."""
import importlib.util
import json
from pathlib import Path
import sys
import threading
import time

from measure import ROOT,OUT,BASE
from iris.engine._home import engine_python
from iris.engine.runtime import Engine
from iris.engine.types import CancelToken,ChatTranscript,EngineHome,InternalSidecar,StatelessTurn,TurnFinished,TurnFailed
from iris.infrastructure.agent_runtime import iris_agent_home
from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget
from iris.storage.result_artifacts import ResultArtifacts
from iris.benchmark.providers import http_json

home=ROOT/'.tmp/iris-benchmark/phase02/focused-artifact-read'
home.mkdir(parents=True,exist_ok=False)
(home/'config.yaml').write_text('model:\n  ollama_num_ctx: 64000\nagent:\n  tool_choice: auto\n',encoding='utf-8')
store=ResultArtifacts(home/'result-store/user')
ref=store.save({'ok':True,'data':{'stdout':'ordinary line\n'*3000+'ERROR AX7391: independent fixture'}},
    session='phase02-read',workspace='',principal='',action='shell.run',execution='synthetic-source',call='source-once')
spec=importlib.util.spec_from_file_location('probe',OUT.parent/'phase-01/probe.py')
probe=importlib.util.module_from_spec(spec);spec.loader.exec_module(probe)
samples=[probe.sample()]
assert samples[0]['commit_free']>8*1024**3
records=[]
cancel=CancelToken()
stop=threading.Event()
def monitor():
    while not stop.wait(1):
        samples.append(probe.sample())
        if samples[-1]['commit_free']<8*1024**3:
            cancel.cancel()
threading.Thread(target=monitor,daemon=True).start()
engine=Engine(InternalSidecar(home=EngineHome(home)),staged_python=engine_python(iris_agent_home()))
def record(kind,payload):
    records.append({'kind':kind,**payload})
    if kind=='model_call' and sum(r['kind']=='model_call' for r in records)>=5:
        cancel.cancel()
engine.bind_execution_recorder(record)
def refuse(action,args):
    raise AssertionError('Source actions must never re-execute during saved result retrieval')
engine.bind_tool_handler(refuse)
timer=threading.Timer(90,cancel.cancel);timer.start()
start=time.monotonic()
try:
    prompt=('Use artifact_read to search the saved output for ERROR. '
            f'Arguments: artifact_id="{ref["artifact_id"]}", operation="search", field="/data/stdout", query="ERROR". '
            'Then use artifact_read operation="read" on that same field and matching line, line_count=1. '
            'Finally reply with the error code only. Do not run terminal or any source action. Omit unnecessary optional arguments.')
    turn=StatelessTurn(ChatTranscript.parse([{'role':'user','content':prompt}]),
        IrisAgentInferenceTarget('gpt-oss:20b','custom',BASE+'/v1','',ollama=True),cancel,
        session_id='phase02-read',allowed_actions=frozenset({'artifact.read','shell.run'}),reasoning_effort='high')
    events=list(engine.run_turn(turn))
    answers=[e.text for e in events if isinstance(e,TurnFinished)]
    errors=[str(e.error) for e in events if isinstance(e,TurnFailed)]
    results=[r for r in records if r['kind']=='tool_result']
    success=bool(answers and answers[-1].strip()=='AX7391' and not errors and len(results)==2 and all(r['ok'] for r in results))
    result={'status':'PASS' if success else 'FAIL','answers':answers,'errors':errors,'records':records,
            'seconds':time.monotonic()-start,'samples':samples,'allocation':http_json(BASE,'/api/ps'),
            'source_reexecution':False,'training_eligible':False}
    (OUT/'live-artifact-read.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    assert success,(answers,errors,len(results))
    print('PASS actual Core artifact search + range read',result['seconds'])
finally:
    timer.cancel();stop.set();engine.shutdown()
