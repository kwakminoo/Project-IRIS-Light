"""Permanent benchmark limits must not masquerade as transient provider failures."""
import io
import json
import urllib.error
import urllib.request
import ast
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from iris.benchmark import providers
from iris.benchmark.core import BudgetExceeded


@pytest.mark.parametrize('error,status', [
    (BudgetExceeded('model call or generation budget exceeded'), 400),
    (BudgetExceeded('tool budget exceeded'), 400),
    (RuntimeError('HTTP 500: provider unavailable'), 500),
])
def test_proxy_distinguishes_terminal_budget_from_provider_outage(monkeypatch, tmp_path, error, status):
    profile = {'model': 'gpt-oss:20b', 'model_digest': 'fixed', 'allocated_context': 131072,
               'max_generation_tokens': 16384, 'max_total_generation_tokens': 131072,
               'max_model_calls': 40, 'max_tool_calls': 64, 'max_seconds': 30,
               'reasoning_effort': 'high', 'concurrency': 1, 'compression_policy': 'off'}
    session = providers.LocalSession({'prompt': 'task', 'tools': [], 'profile': profile,
                                      'base_url': 'http://127.0.0.1:11437'}, tmp_path)
    observed = []

    def stopped(*args):
        raise error

    def request(task_json):
        task = json.loads(task_json)
        request = urllib.request.Request(task['base_url'] + '/v1/chat/completions',
            data=json.dumps({'model': 'gpt-oss:20b', 'messages': []}).encode(),
            headers={'Content-Type': 'application/json'})
        with pytest.raises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request, timeout=5)
        observed.append((caught.value.code, json.loads(caught.value.read())))

    monkeypatch.setattr(session, 'complete', stopped)
    child = SimpleNamespace(stdin=SimpleNamespace(write=request, flush=lambda: None, close=lambda: None),
                            stdout=io.StringIO('{"t":"done"}\n'), poll=lambda: 0, wait=lambda **k: 0)
    monkeypatch.setattr(providers.subprocess, 'Popen', lambda *a, **k: child)
    with pytest.raises(RuntimeError, match=str(error)):
        session.iris('unused')
    assert observed == [(status, {'error': {'message': str(error), 'type': 'benchmark_boundary'}})]


@pytest.mark.parametrize('valid', [False, True])
@pytest.mark.parametrize('broken_stdout', [False, True])
def test_bfcl_worker_preserves_official_set_diagnostics_before_output(tmp_path, valid, broken_stdout):
    root = Path(__file__).resolve().parents[1]
    python = root / '.tmp/iris-benchmark/venv/Scripts/python.exe'
    payload = {'score': {'accuracy': int(valid)}, 'success': valid,
               'official': {'valid': valid, 'details': [{'missing': {'alpha', 'beta'}, 'empty': set()}]},
               'calls': [{'input_tokens': 12, 'generated_tokens': 3}], 'tools': []}
    script = f'''from iris.benchmark import official, bfcl_adapter
import sys
bfcl_adapter.run = lambda request: {payload!r}
class BrokenOutput:
    def write(self, text):
        raise BrokenPipeError('closed consumer')
    def flush(self):
        pass
if {broken_stdout!r}: sys.stdout = BrokenOutput()
official.main()
'''
    child = subprocess.run([str(python), '-X', 'utf8', '-c', script], cwd=root,
                           input=json.dumps({'action': 'bfcl', 'workspace': str(tmp_path)}),
                           text=True, encoding='utf-8', capture_output=True, timeout=30)
    if broken_stdout:
        assert 'BrokenPipeError' in child.stderr, child.stderr
    else:
        assert child.returncode == 0, child.stderr
    saved = json.loads((tmp_path / 'official-result.json').read_text(encoding='utf-8'))
    assert saved['score'] == {'accuracy': int(valid)} and saved['success'] is valid
    assert ast.literal_eval(saved['official']['details'][0]['missing']) == {'alpha', 'beta'}
    assert saved['official']['details'][0]['empty'] == 'set()'
    assert saved['calls'] == payload['calls']
    if not broken_stdout:
        assert json.loads(child.stdout) == saved
