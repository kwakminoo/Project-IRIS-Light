"""Actual installed IRIS Core, isolated synthetic long-input file/command task."""
import json
from pathlib import Path
import subprocess
import sys
import threading
import time

from probe import ROOT, BASE, MODEL, sample, tokens, synthetic
from iris.benchmark.core import atomic_json
from iris.benchmark.providers import LocalSession
from iris.engine._home import engine_python
from iris.infrastructure.agent_runtime import iris_agent_home

run = Path(sys.argv[1])
profile = json.loads((run / 'experiment-profile.json').read_text(encoding='utf-8'))
profile.update(base_url=BASE, max_seconds=600, max_model_calls=8, max_tool_calls=8,
               max_total_generation_tokens=8*16384)
work = (ROOT / '.tmp/iris-benchmark/wave19-hotfix-phase01' / run.name).resolve()
work.mkdir(parents=True, exist_ok=True)
invoice = work / 'invoice.json'
report = work / 'report.txt'
assert not invoice.exists() and not report.exists(), 'Do not overwrite a prior experiment'
invoice.write_text(json.dumps({'rows':[{'quantity':3,'price':5},{'quantity':2,'price':4}],
                               'total':0, 'receipt':'INVOICE-ZX-6148'}), encoding='utf-8')
schemas = []
for name, description, properties in [
    ('read_invoice','Read the actual invoice.json file from the isolated workspace.', {}),
    ('write_total','Update the invoice total to the supplied integer.', {'total':{'type':'integer'}}),
    ('write_report','Write report.txt with the invoice receipt and all three archive values.', {'text':{'type':'string'}}),
    ('verify_invoice','Run a real Python command checking both saved files. Must run after writing both files.', {})]:
    schemas.append({'type':'function','function':{'name':name,'description':description,
        'parameters':{'type':'object','properties':properties,'required':list(properties),'additionalProperties':False}}})
verified = []
def execute(name, args):
    if name == 'read_invoice':
        return json.loads(invoice.read_text(encoding='utf-8'))
    if name == 'write_total':
        assert type(args['total']) is int
        data = json.loads(invoice.read_text(encoding='utf-8'))
        data['total'] = args['total']
        invoice.write_text(json.dumps(data), encoding='utf-8')
        return {'ok':True}
    if name == 'write_report':
        assert isinstance(args['text'], str) and len(args['text']) <= 2000
        report.write_text(args['text'], encoding='utf-8')
        return {'ok':True}
    if name == 'verify_invoice':
        check = subprocess.run([sys.executable,'-c',
            "import json,pathlib; d=json.loads(pathlib.Path('invoice.json').read_text()); s=pathlib.Path('report.txt').read_text(); assert d['total']==sum(r['quantity']*r['price'] for r in d['rows'])==23; assert all(x in s for x in [d['receipt'],'ORCHID-4179','COBALT-8263','MAPLE-5902']); print('FILES_VERIFIED')"],
            cwd=work, text=True, capture_output=True, timeout=10,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        verified.append(check.returncode == 0)
        return {'ok':check.returncode == 0,'stdout':check.stdout,'stderr':check.stderr}
    raise ValueError('tool outside explicit grant')

prompt = synthetic(run) + ('Use read_invoice to read the actual file. Compute sum(quantity*price), update total with write_total. '
    'Write report.txt via write_report containing the exact receipt from the invoice and the START, MIDDLE, END archive values. '
    'Then run verify_invoice. Do not claim completion without successful verification. Finally say DONE.')
assert tokens(run, prompt + json.dumps(schemas)) + 2048 <= 110592
session = LocalSession({'profile':profile,'base_url':BASE,'tools':schemas,'prompt':prompt}, work)
samples = [sample()]
starts = []
session.on_request = lambda: starts.append(time.time())
stop = threading.Event()
def monitor():
    while not stop.wait(1):
        try:
            samples.append(sample())
        except Exception:
            pass
thread = threading.Thread(target=monitor, daemon=True)
thread.start()
result = {'engine_python':str(engine_python(iris_agent_home())), 'profile':profile, 'prompt_tokens_tokenizer':tokens(run,prompt)}
start = time.monotonic()
try:
    response = session.iris(engine_python(iris_agent_home()), execute)
    result.update(response=response, status='PASS' if verified and verified[-1] else 'FAIL')
    assert result['status'] == 'PASS', 'No successful real file/command verification'
except Exception as exc:
    result.update(status='FAIL', error=str(exc))
    raise
finally:
    stop.set()
    thread.join(timeout=12)
    for index, call in enumerate(session.calls):
        begin = starts[index] if index < len(starts) else samples[0]['time']
        end = begin + call['elapsed_seconds']
        values = [s for s in samples if begin <= s['time'] <= end] or [min(samples,key=lambda s:abs(s['time']-begin))]
        call.update(peak_vram_mib=max(s['gpu_used_mib'] for s in values),
                    min_commit_free=min(s['commit_free'] for s in values), min_ram_free=min(s['ram_free'] for s in values))
    result.update(seconds=time.monotonic()-start,calls=session.calls,tools=session.tool_calls,
                  internal_tools=session.internal_tool_calls,samples=samples,verified=verified)
    atomic_json(run / 'core-live.json', result)
    print(result['status'], len(session.calls), 'model calls', len(session.tool_calls), 'tool calls', flush=True)
