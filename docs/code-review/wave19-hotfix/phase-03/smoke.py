"""One bounded real native workflow on independent synthetic data; never a benchmark score."""
import difflib
import json
import subprocess
import sys
import time
from pathlib import Path

from prepare import ROOT, OUT, read, environment
from iris.benchmark.core import atomic_json
from iris.benchmark.providers import LocalSession
from iris.engine._home import engine_python
from iris.infrastructure.agent_runtime import iris_agent_home


def main():
    state = environment()
    atomic_json(OUT / 'smoke-environment.json', state)
    assert state['resources'].get('commit_free', 0) >= 8 * 1024**3, 'memory resource gate'
    assert not any(p['name'].lower().startswith('python') for p in state['processes']), 'training process candidate'
    for value in state['wsl'].values():
        assert value['returncode'] == 0
        assert not any(any(s in line.lower() for s in ('qlora', 'accelerate', 'train.py', 'train_'))
                       for line in value['candidates']), 'WSL training candidate'
    assert all(not state['servers'][str(p)]['ps']['models'] for p in (11434, 11436))
    work = ROOT / '.tmp/iris-benchmark/phase03-smoke'
    work.mkdir(exist_ok=False)
    original = 'def add(a, b):\n    return a - b\n'
    (work / 'calc.py').write_text(original)
    (work / 'keep.txt').write_text('KEEP-1903')
    (work / 'check.py').write_text("from calc import add\nassert add(19,23)==42\nassert open('keep.txt').read()=='KEEP-1903'\nprint('VERIFIED-42')\n")
    tools = [{'type': 'function', 'function': {'name': name, 'description': description,
        'parameters': {'type': 'object', 'properties': properties, 'required': list(properties), 'additionalProperties': False}}}
        for name, description, properties in (
            ('run_command', 'Run a synthetic diagnostic log or the local Python verification test.',
             {'command': {'type': 'string', 'enum': ['emit_log', 'check']}}),
            ('read_file', 'Read the synthetic source file.', {'path': {'type': 'string', 'enum': ['calc.py']}}),
            ('write_file', 'Actually replace the synthetic source file.', {'path': {'type': 'string', 'enum': ['calc.py']}, 'content': {'type': 'string'}}))]
    profile = {**read(OUT / 'baseline-profile.json'), 'max_model_calls': 16, 'max_tool_calls': 24, 'max_seconds': 300}
    log_calls = []
    def execute(name, args):
        if name in ('read_file', 'write_file'):
            assert args['path'] == 'calc.py'
            if name == 'read_file':
                return {'ok': True, 'content': (work / 'calc.py').read_text()}
            (work / 'calc.py').write_text(args['content'], encoding='utf-8')
            return {'ok': True}
        assert name == 'run_command'
        if args['command'] == 'emit_log':
            log_calls.append(1)
            if len(log_calls) > 1:
                return {'ok': False, 'error': 'Retrieve the saved output; source must run once.'}
            return {'ok': True, 'stdout': '\n'.join(f'line {i}: synthetic diagnostic' for i in range(5000)) + '\nERROR AX1903: addition returns subtraction', 'exit_code': 0}
        assert args['command'] == 'check'
        p = subprocess.run([sys.executable, 'check.py'], cwd=work, capture_output=True, text=True, timeout=15)
        return {'ok': p.returncode == 0, 'stdout': p.stdout, 'stderr': p.stderr, 'exit_code': p.returncode}
    prompt = ('Work on this synthetic repository. Preserve keep.txt. Run emit_log exactly once; find ERROR in its saved '
              'artifact using artifact_read, field /stdout. Read calc.py, actually fix its addition bug with write_file, '
              'then run check. Report the error code and actual test output. Do not repeat emit_log.\n'
              'Reference appendix (irrelevant to the fix):\n' + '\n'.join(f'entry {i}: independent synthetic text' for i in range(1000)))
    session = LocalSession({'prompt': prompt, 'tools': tools, 'profile': profile, 'base_url': profile['base_url']}, work)
    result = {'training_eligible': False, 'score_scope': 'synthetic integration only'}
    start = time.monotonic()
    try:
        result['response'] = session.iris(engine_python(iris_agent_home()), execute)
    except Exception as exc:
        result['error'] = str(exc)
    p = subprocess.run([sys.executable, 'check.py'], cwd=work, capture_output=True, text=True, timeout=15)
    patch = ''.join(difflib.unified_diff(original.splitlines(True), (work / 'calc.py').read_text().splitlines(True), fromfile='a/calc.py', tofile='b/calc.py'))
    result.update(calls=session.calls, tools=session.tool_calls, internal=session.internal_tool_calls,
        elapsed_seconds=time.monotonic()-start, verification={'returncode': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr},
        patch=patch, source_calls=len(log_calls), keep_preserved=(work / 'keep.txt').read_text() == 'KEEP-1903')
    result['passed'] = (not result.get('error') and p.returncode == 0 and bool(patch) and len(log_calls) == 1
        and result['keep_preserved'] and any(r.get('outcome') == 'artifact_query' and r.get('result', {}).get('ok') for r in session.internal_tool_calls))
    atomic_json(OUT / 'live-smoke.json', result)
    print(json.dumps({k: result.get(k) for k in ('passed', 'error', 'elapsed_seconds', 'source_calls', 'verification')}))


if __name__ == '__main__':
    main()
