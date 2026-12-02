import datetime
import json
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path.cwd()))
from iris.benchmark.core import atomic_json
from iris.benchmark.providers import LocalSession, http_json
from iris.benchmark.swe_adapter import resources
from iris.engine._home import engine_python
from iris.infrastructure.agent_runtime import iris_agent_home

out = Path('docs/code-review/wave19/recovery-02')
profile = json.loads((out / 'recovery-profile.json').read_text(encoding='utf-8'))
base = profile['base_url']
work = Path('.tmp/iris-benchmark/recovery-gate-02').resolve()
result = {'started_at': datetime.datetime.now().astimezone().isoformat(), 'reloads': [], 'native': {}}

def save():
    atomic_json(out / 'runtime-gate.json', result)

try:
    for index in range(2):
        start = time.monotonic()
        http_json(base, '/api/generate', {'model': profile['model'], 'keep_alive': 0, 'stream': False}, timeout=30)
        http_json(base, '/api/generate', {'model': profile['model'], 'keep_alive': '30m', 'stream': False,
                  'options': {'num_ctx': 32768}}, timeout=240)
        state = resources()
        assert state['commit_free'] >= 8 * 1024**3, state
        schema = {'type': 'function', 'function': {'name': 'echo_value', 'description': 'Return the supplied value.',
                  'parameters': {'type': 'object', 'properties': {'value': {'type': 'string'}}, 'required': ['value']}}}
        marker = f'IRIS_RECOVERY_{index}'
        session = LocalSession({'profile': profile, 'base_url': base, 'tools': [schema],
                  'prompt': f'Call echo_value with value {marker}, then report the exact returned value.'}, work / f'reload-{index}')
        response = session.raw(lambda name, args: {'ok': True, 'value': args['value']})
        assert session.tool_calls and marker in response['answer'], response
        result['reloads'].append({'seconds': time.monotonic()-start, 'resources': state,
                                  'response': response, 'calls': session.calls, 'tools': session.tool_calls,
                                  'models': http_json(base, '/api/ps')})
        save()
        print('reload/tool round trip PASS', index, flush=True)

    engine = engine_python(iris_agent_home())
    for track in ['B', 'C']:
        task_work = work / ('native-' + track)
        task_work.mkdir(parents=True, exist_ok=True)
        invoice = task_work / 'invoice.json'
        invoice.write_text(json.dumps({'rows': [{'quantity': 3, 'price': 5}, {'quantity': 2, 'price': 4}], 'total': 0}), encoding='utf-8')
        schemas = []
        for name, description, properties in [
            ('read_invoice', 'Read invoice.json from this isolated task workspace.', {}),
            ('write_total', 'Set invoice.json total to the supplied integer.', {'total': {'type': 'integer'}}),
            ('verify_invoice', 'Run a Python command that independently checks the saved invoice total.', {})]:
            schemas.append({'type': 'function', 'function': {'name': name, 'description': description,
                'parameters': {'type': 'object', 'properties': properties, 'required': list(properties), 'additionalProperties': False}}})
        verified = []
        def execute(name, args):
            if name == 'read_invoice':
                return json.loads(invoice.read_text(encoding='utf-8'))
            if name == 'write_total':
                assert type(args['total']) is int
                value = json.loads(invoice.read_text(encoding='utf-8')); value['total'] = args['total']
                invoice.write_text(json.dumps(value), encoding='utf-8')
                return {'ok': True}
            if name == 'verify_invoice':
                check = subprocess.run([sys.executable, '-c',
                    "import json; d=json.load(open('invoice.json')); assert d['total']==sum(x['quantity']*x['price'] for x in d['rows']); print('VERIFIED')"],
                    cwd=task_work, text=True, capture_output=True, timeout=10)
                verified.append(check.returncode == 0)
                return {'ok': check.returncode == 0, 'stdout': check.stdout, 'stderr': check.stderr}
            raise ValueError('tool outside grant')
        session = LocalSession({'profile': {**profile, 'max_model_calls': 16}, 'base_url': base, 'tools': schemas,
            'prompt': 'Read invoice.json, compute the sum of quantity times price for all rows, fix its total, then run verify_invoice. Say DONE only after successful verification.'}, task_work)
        response = session.raw(execute) if track == 'B' else session.iris(engine, execute)
        valid = bool(verified and verified[-1]) and json.loads(invoice.read_text())['total'] == 23
        result['native'][track] = {'verified': valid, 'response': response, 'calls': session.calls,
                                  'tools': session.tool_calls, 'internal_tool_calls': session.internal_tool_calls}
        save()
        assert valid, result['native'][track]
        print('native file/command verification PASS', track, flush=True)

    notes = '\n'.join(f'Record {i:04}: reference entry, do not change its identifier.' for i in range(500))
    session = LocalSession({'profile': profile, 'base_url': base, 'tools': [],
        'prompt': notes + '\nReturn only the number of records above as a decimal integer.'}, work / 'long')
    response = session.raw()
    result['long'] = {'response': response, 'calls': session.calls, 'resources': resources()}
    assert response['answer'].strip() == '500', response
    assert session.calls[0]['input_tokens'] > 4000
    assert result['long']['resources']['commit_free'] >= 8 * 1024**3
    result['status'] = 'PASS'
except Exception as exc:
    result['status'] = 'FAIL'; result['error'] = str(exc)
    raise
finally:
    result['finished_at'] = datetime.datetime.now().astimezone().isoformat()
    save()
