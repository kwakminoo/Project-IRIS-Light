"""Ordinary native chat, cold-start home/IDE sidecar and real Qt context gauge."""
import json
import os
from pathlib import Path
import sys
import time
import threading
import subprocess
from dataclasses import asdict

from probe import ROOT, BASE, MODEL, sample
from iris.benchmark.core import atomic_json
from iris.benchmark.providers import http_json
from iris.engine._home import engine_python
from iris.engine.runtime import Engine
from iris.engine.types import CancelToken, ChatTranscript, EngineHome, InternalSidecar, StatelessTurn, TurnFinished, TurnFailed
from iris.infrastructure.agent_runtime import iris_agent_home
from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget
from iris.infrastructure.ollama_client import OllamaClient

run = Path(sys.argv[1]).resolve()
work = ROOT / '.tmp/iris-benchmark/wave19-hotfix-surfaces'
work.mkdir(parents=True, exist_ok=True)
results = {}
samples = [sample()]
stop = threading.Event()
def monitor():
    while not stop.wait(1):
        try:
            samples.append(sample())
        except Exception:
            pass
threading.Thread(target=monitor, daemon=True).start()
def metrics(begin):
    values = samples[begin:] or samples[-1:]
    return {'peak_vram_mib':max(s['gpu_used_mib'] for s in values),
            'min_commit_free':min(s['commit_free'] for s in values),
            'min_ram_free':min(s['ram_free'] for s in values)}
client = OllamaClient(BASE)
http_json(BASE, '/api/generate', {'model':MODEL,'stream':False,'keep_alive':0}, timeout=60)
assert client.loaded_context_length(MODEL) is None
layers = client.context_window_layers(MODEL)
assert layers.effective_loaded is None and layers.safe_usable_budget == 4096
results['unloaded'] = vars(layers)
for surface in ['home','ide']:
    home = work / surface
    home.mkdir(exist_ok=True)
    (home / 'config.yaml').write_text('model:\n  ollama_num_ctx: 64000\nagent:\n  tool_choice: auto\n', encoding='utf-8')
    engine = Engine(InternalSidecar(home=EngineHome(home)), staged_python=engine_python(iris_agent_home()))
    calls = []
    sample_begin = len(samples)
    engine.bind_execution_recorder(lambda kind,payload: calls.append(payload) if kind == 'model_call' else None)
    start = time.monotonic()
    try:
        turn = StatelessTurn(ChatTranscript.parse([{'role':'user','content':'Compute 27+35. Reply with the integer only.'}]),
            IrisAgentInferenceTarget(MODEL,'custom',BASE+'/v1','',ollama=True), CancelToken(),
            speak_surface=surface, allowed_actions=frozenset(), reasoning_effort='high', auto_compact=True)
        events = list(engine.run_turn(turn))
        finished = [ev.text for ev in events if isinstance(ev,TurnFinished)]
        failed = [str(ev.error) for ev in events if isinstance(ev,TurnFailed)]
        results[surface] = {'answer':finished,'errors':failed,'calls':calls,'seconds':time.monotonic()-start,
                            'layers':vars(client.context_window_layers(MODEL)), **metrics(sample_begin)}
        assert not failed and finished and finished[-1].strip() == '62', results[surface]
        assert results[surface]['layers']['effective_loaded'] == 131072
    finally:
        engine.shutdown()
        atomic_json(run / 'surfaces-live.json', results)
        for log in (home / 'logs').glob('sidecar-*.log'):
            (run / f'{surface}-{log.name}').write_bytes(log.read_bytes())

start = time.monotonic()
sample_begin = len(samples)
events = list(client.stream_chat(MODEL,[{'role':'user','content':'Compute 27+35. Reply with the integer only.'}],think='high'))
answer = ''.join(ev.get('content') or '' for ev in events)
if events[-1].get('usage') is not None:
    events[-1]['usage'] = asdict(events[-1]['usage'])
results['api_chat'] = {'answer':answer,'terminal':events[-1], 'seconds':time.monotonic()-start,
                       'layers':vars(client.context_window_layers(MODEL)), **metrics(sample_begin)}
# Do not persist private reasoning in the native terminal event.
raw = results['api_chat']['terminal'].get('raw', {})
raw.get('message',{}).pop('thinking',None)
results['api_chat']['terminal'].pop('thinking',None)
assert answer.strip() == '62' and client.loaded_context_length(MODEL) == 131072
atomic_json(run / 'surfaces-live.json', results)

subprocess.run([sys.executable,str(Path(__file__).with_name('ui-live.py')),str(run)],check=True,timeout=45)
results['ui'] = json.loads((run/'ui-live.json').read_text(encoding='utf-8'))
stop.set()
results['samples'] = samples
atomic_json(run / 'surfaces-live.json', results)
print('PASS cold home, IDE, native chat, live UI gauge', flush=True)
