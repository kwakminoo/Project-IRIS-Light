"""Bounded real Core/Ollama task on independent synthetic files and commands."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import threading
import time

from measure import ROOT, OUT, BASE
from iris.engine._home import engine_python
from iris.engine.runtime import Engine
from iris.engine.types import CancelToken, ChatTranscript, EngineHome, InternalSidecar, StatelessTurn, TurnFinished, TurnFailed
from iris.infrastructure.agent_runtime import iris_agent_home
from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget
from iris.infrastructure.speak_capability import engine_tool_bindings, validate_tool_arguments
from iris.benchmark.providers import http_json

spec=importlib.util.spec_from_file_location('phase01_probe',OUT.parent/'phase-01/probe.py')
probe=importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
label=sys.argv[1] if len(sys.argv)>1 else 'after'
work=ROOT/'.tmp/iris-benchmark/phase02'/('artifacts-'+label)
work.mkdir(parents=True,exist_ok=False)
home=work/'engine'
home.mkdir()
(home/'config.yaml').write_text('model:\n  ollama_num_ctx: 64000\nagent:\n  tool_choice: auto\n  max_turns: 14\n',encoding='utf-8')
(work/'calc.py').write_text('def add(a, b):\n    return a - b\n',encoding='utf-8')
(work/'keep.txt').write_text('KEEP-7391',encoding='utf-8')
(work/'emit.py').write_text("for i in range(6000): print(f'line {i}: synthetic diagnostic')\nprint('ERROR AX7391: addition returns subtraction')\n",encoding='utf-8')
(work/'check.py').write_text("from calc import add\nassert add(19,23)==42\nassert open('keep.txt').read()=='KEEP-7391'\nprint('VERIFIED-42')\n",encoding='utf-8')
(work/'document.txt').write_text('\n'.join(f'Paragraph {i}: independent synthetic document.' for i in range(1600))+'\nDOCUMENT CODE: DOC-MAPLE-52',encoding='utf-8')
calls=[]
records=[]
contracts={b.canonical_action:b.input_schema for b in engine_tool_bindings('home')}
samples=[probe.sample()]
assert samples[0]['commit_free']>8*1024**3,'insufficient commit headroom'
stop=threading.Event()
cancel=CancelToken()
def monitor():
    while not stop.wait(1):
        samples.append(probe.sample())
        if samples[-1]['commit_free'] < 8*1024**3:
            cancel.cancel()
threading.Thread(target=monitor,daemon=True).start()
def handler(action,args):
    calls.append({'action':action,'args':args})
    validate_tool_arguments(contracts[action],args)
    if len(calls)>8:
        cancel.cancel()
        raise ValueError('synthetic tool budget exhausted')
    if action=='shell.run':
        command=args.get('command','').strip()
        if command not in {'python emit.py','python check.py'}:
            return {'ok':False,'action':action,'status':'error','error':'Allowed commands: python emit.py or python check.py'}
        if command=='python emit.py' and sum(c['args'].get('command')==command for c in calls)>1:
            raise ValueError('log execution must not repeat; use artifact_read')
        proc=subprocess.run([sys.executable,command.split()[-1]],cwd=work,capture_output=True,text=True,timeout=15)
        data={'stdout':proc.stdout,'stderr':proc.stderr,'exit_code':proc.returncode}
        return {'ok':proc.returncode==0,'action':action,'status':'success' if proc.returncode==0 else 'error','data':data}
    path=args.get('rel_path') or args.get('path')
    if path not in {'missing.txt','document.txt','calc.py'}:
        raise ValueError('synthetic file scope denied')
    if action=='project.read_file':
        if not (work/path).is_file():
            return {'ok':False,'action':action,'status':'error','error':'file not found; read document.txt instead'}
        original=(work/path).read_text(encoding='utf-8')
        lines=original.splitlines(keepends=True)
        selected=''.join(lines[args.get('start_line',1)-1:args.get('end_line',len(lines))])
        data=selected.encode('utf-8')[:args.get('max_bytes',1048576)]
        return {'ok':True,'action':action,'status':'success','data':{'content':data.decode('utf-8',errors='ignore'),
                'truncated':len(data)<len(selected.encode('utf-8'))}}
    if action=='project.write_file' and path=='calc.py':
        (work/path).write_text(args['content'],encoding='utf-8')
        return {'ok':True,'action':action,'status':'success','data':{'path':path}}
    raise ValueError('synthetic action denied')

engine=Engine(InternalSidecar(home=EngineHome(home)),staged_python=engine_python(iris_agent_home()))
engine.bind_tool_handler(handler)
def record(kind,payload):
    records.append({'kind':kind,**payload})
    if kind=='model_call' and sum(r['kind']=='model_call' for r in records)>=14:
        cancel.cancel()
engine.bind_execution_recorder(record)
timer=threading.Timer(240,cancel.cancel)
timer.start()
start=time.monotonic()
try:
    prompt=('Synthetic task. Preserve keep.txt and do not send anything externally. '
            '1. Use terminal command `python emit.py` exactly once. Search its saved artifact /data/stdout for ERROR; do not repeat the command. '
            '2. Use read_file on missing.txt; recover its error by reading document.txt with max_bytes=100000, then search that saved artifact /data/content for DOCUMENT CODE. '
            '3. Read calc.py and fix its addition bug using write_file. '
            '4. Use terminal command `python check.py` to verify. '
            'Return the ERROR code, DOCUMENT CODE, and actual test stdout. '
            'Large results contain artifact_id; use artifact_read with operation search or read. Omit unnecessary optional arguments. All file paths are relative to the synthetic workspace.')
    turn=StatelessTurn(ChatTranscript.parse([{'role':'user','content':prompt}]),
        IrisAgentInferenceTarget('gpt-oss:20b','custom',BASE+'/v1','',ollama=True),cancel,
        speak_surface='home',reasoning_effort='high',auto_compact=True,
        allowed_actions=frozenset({'shell.run','project.read_file','project.write_file','artifact.read'}))
    events=list(engine.run_turn(turn))
    answers=[e.text for e in events if isinstance(e,TurnFinished)]
    errors=[str(e.error) for e in events if isinstance(e,TurnFailed)]
    verified=subprocess.run([sys.executable,'check.py'],cwd=work,capture_output=True,text=True,timeout=15)
    result={'answers':answers,'errors':errors,'seconds':time.monotonic()-start,'calls':calls,'records':records,
            'verification':{'returncode':verified.returncode,'stdout':verified.stdout},'samples':samples,
            'allocation':http_json(BASE,'/api/ps'),'training_eligible':False}
    (OUT/f'live-artifacts-{label}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    assert not errors and verified.returncode==0 and (work/'keep.txt').read_text()=='KEEP-7391',result['verification']
    assert answers and all(v in answers[-1] for v in ('AX7391','DOC-MAPLE-52','VERIFIED-42')),answers
    assert sum(c['args'].get('command')=='python emit.py' for c in calls)==1
    print('PASS artifacts + error recovery + actual file edit/test',result['seconds'])
finally:
    stop.set()
    timer.cancel()
    engine.shutdown()
