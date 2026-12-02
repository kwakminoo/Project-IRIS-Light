"""Synthetic parallel calls through the actual BFCL adapter and official checker."""
import contextlib
import copy
import json
import sys
import tempfile
import types
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from iris.benchmark.bfcl_adapter import run
from iris.benchmark.providers import LocalSession, local_network_only
from iris.benchmark import providers
from iris.benchmark.runner import code_version

DOC = Path(__file__).resolve().parent
profile = json.loads((DOC.parent / 'recovery-04/initial-profile.json').read_text())
profile['iris_code_version'] = code_version()
engine = json.loads((ROOT / '.tmp/iris-benchmark/runs/wave19-initial-04/manifest.json').read_text())['engine_python']
live, before, replay = '--live' in sys.argv, '--before' in sys.argv, '--replay' in sys.argv
entry = {'id': 'parallel_iris_submission_contract', 'question': [[{'role': 'user', 'content':
         'Submit both tool calls together in a single batch: lookup with id 3 and lookup_second with id 4. Do not wait for tool results between these two independent calls.'}]],
         'function': [{'name': name, 'description': 'Look up an integer identifier.', 'parameters': {
             'type': 'dict', 'properties': {'id': {'type': 'integer', 'description': 'Identifier.'}}, 'required': ['id']}}
             for name in ('lookup', 'lookup_second')]}
driver_patch = contextlib.nullcontext()
if before:
    old = types.ModuleType('old_native_driver')
    with zipfile.ZipFile(ROOT / '.tmp/iris-benchmark/initial-04-source-snapshot.zip') as archive:
        exec(compile(archive.read('iris/benchmark/native_driver.py'), 'initial04/native_driver.py', 'exec'), old.__dict__)
    class OldDriver(old.NativeStepDriver):
        submitted_calls = []
        def next(self, messages, tools, **kwargs):
            return super().next(messages, tools)
    driver_patch = patch('iris.benchmark.bfcl_adapter.NativeStepDriver', OldDriver)
results = []
with driver_patch:
    for track, second_id, expected in ([('C', 4, 1)] if replay else [('B', 4, 1), ('C', 4, 1)] if live else [('C', 4, 1), ('C', 5, 0)]):
        def fake_iris(session, python, handler):
            calls = [{'id': str(i), 'type': 'function', 'function': {'name': name, 'arguments': json.dumps({'id': value})}}
                     for i, (name, value) in enumerate((('lookup', 3), ('lookup_second', second_id)))]
            session.on_response({'id': 'synthetic', 'object': 'chat.completion', 'created': 0, 'model': 'synthetic',
                'choices': [{'index': 0, 'message': {'role': 'assistant', 'content': None, 'tool_calls': calls}, 'finish_reason': 'tool_calls'}],
                'usage': {'prompt_tokens': 0, 'completion_tokens': 0, 'total_tokens': 0}})
            for name, value in (('lookup', 3), ('lookup_second', second_id)):
                handler(name, {'id': value})
            session.on_request()
            assert session.cancelled
            raise RuntimeError('benchmark session closed')
        inference_patch = contextlib.nullcontext() if live or replay else patch.object(LocalSession, 'iris', fake_iris)
        http_json = providers.http_json
        def replay_http(base, path, payload=None, **kwargs):
            if path != '/v1/chat/completions':
                return http_json(base, path, payload, **kwargs)
            names = {t['function']['name'] for t in payload['tools']}
            calls = [{'id': str(i), 'type': 'function', 'function': {'name': name, 'arguments': json.dumps({'id': value})}}
                     for i, (name, value) in enumerate((('lookup', 3), ('lookup_second', 4)))]
            if 'tool_call' in names:
                calls = [{'id': 'batch', 'type': 'function', 'function': {'name': 'tool_call', 'arguments': json.dumps({
                    'calls': [{'name': 'lookup', 'arguments': {'id': 3}}, {'name': 'lookup_second', 'arguments': {'id': 4}}]})}}]
            return {'id': 'synthetic-native-replay', 'object': 'chat.completion', 'created': 0, 'model': profile['model'],
                    'choices': [{'index': 0, 'message': {'role': 'assistant', 'content': None, 'tool_calls': calls}, 'finish_reason': 'tool_calls'}],
                    'usage': {'prompt_tokens': 100, 'completion_tokens': 10, 'total_tokens': 110}}
        provider_patch = patch.object(providers, 'http_json', replay_http) if replay else contextlib.nullcontext()
        with tempfile.TemporaryDirectory(dir=ROOT / '.tmp/iris-benchmark') as work, inference_patch, provider_patch, \
             patch('bfcl_eval.utils.load_dataset_entry', side_effect=lambda *a, **k: [copy.deepcopy(entry)]), \
             patch('bfcl_eval.utils.load_ground_truth_entry', return_value=[{'id': entry['id'], 'ground_truth':
                 [{'lookup': {'id': [3]}}, {'lookup_second': {'id': [4]}}]}]), local_network_only():
            result = run({'row': {'id': entry['id'], 'category': 'parallel'}, 'track': track, 'profile': profile,
                          'base_url': profile['base_url'], 'workspace': work, 'engine_python': engine})
        row = {'track': track, 'live': live, 'synthetic_provider_replay': replay, 'before': before, 'score': result.get('score'),
               'expected_score': expected, 'error': result.get('error'), 'model_calls': len(result.get('calls', [])),
               'submitted_calls': result.get('submitted_call_count'), 'code_version': code_version(),
               'calls': [{k: c.get(k) for k in ('request_sha256', 'input_tokens', 'generated_tokens', 'finish_reason', 'elapsed_seconds', 'provider_error')}
                         for c in result.get('calls', [])]}
        results.append(row)
        print(json.dumps(row), flush=True)
assert all(r['score'] is not None and not r['error'] for r in results), results
if not live:
    assert all(r['score'] == {'accuracy': r['expected_score']} for r in results), results
if replay:
    assert results[0]['submitted_calls'] == 2 and results[0]['model_calls'] == 1, results
if live:
    (DOC / 'initial-profile.json').write_text(json.dumps(profile, indent=2), encoding='utf-8')
