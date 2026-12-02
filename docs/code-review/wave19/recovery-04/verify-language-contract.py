"""Synthetic Java/JS contract through the real BFCL adapter and official AST checker."""
import contextlib
import copy
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from iris.benchmark.bfcl_adapter import run
from iris.benchmark.providers import local_network_only
from iris.benchmark.runner import code_version
from bfcl_eval.model_handler.api_inference.openai_completion import OpenAICompletionsHandler

profile = json.loads((ROOT / 'docs/code-review/wave19/recovery-03/initial-profile.json').read_text())
profile['iris_code_version'] = code_version()
engine = json.loads((ROOT / '.tmp/iris-benchmark/runs/wave19-initial-03/manifest.json').read_text())['engine_python']
live = '--live' in sys.argv
results = []
for category in ('simple_java', 'simple_javascript'):
    for track, returned_id, expected_score in ([('B', 3, 1), ('C', 3, 1)] if live else [('B', 3, 1), ('B', 4, 0)]):
        task_id = category + '_iris_contract'
        entry = {'id': task_id, 'question': [[{'role': 'user', 'content': 'Call lookup with id 3 using the provided tool.'}]],
                 'function': [{'name': 'lookup', 'description': 'Look up an integer identifier.',
                               'parameters': {'type': 'dict', 'properties': {'id': {'type': 'integer', 'description': 'Identifier.'}}, 'required': ['id']}}]}
        def load(category, include_prereq=True, include_language_specific_hint=True):
            value = copy.deepcopy(entry)
            if include_language_specific_hint:
                value['function'][0]['parameters']['properties']['id'].update(type='string', description='Java/JavaScript integer in string representation.')
            return [value]
        def inference(self, value, **kwargs):
            assert value['function'][0]['parameters']['properties']['id']['type'] == 'string'
            return [{'lookup': json.dumps({'id': str(returned_id)})}], {}
        inference_patch = contextlib.nullcontext() if live else patch.object(OpenAICompletionsHandler, 'inference', inference)
        with tempfile.TemporaryDirectory(dir=ROOT / '.tmp/iris-benchmark') as work, inference_patch, \
             patch('bfcl_eval.utils.load_dataset_entry', load), \
             patch('bfcl_eval.utils.load_ground_truth_entry', return_value=[{'id': task_id, 'ground_truth': [{'lookup': {'id': [3]}}]}]), \
             local_network_only():
            result = run({'row': {'id': task_id, 'category': category}, 'track': track, 'profile': profile,
                          'base_url': profile['base_url'], 'workspace': work, 'engine_python': engine})
        results.append({'category': category, 'track': track, 'live': live, 'score': result.get('score'),
                        'expected_score': expected_score, 'code_version': profile['iris_code_version'],
                        'error': result.get('error'), 'model_calls': len(result.get('calls', [])),
                        'calls': [{k: c.get(k) for k in ('request_sha256', 'input_tokens', 'generated_tokens', 'finish_reason', 'elapsed_seconds', 'provider_error')} for c in result.get('calls', [])]})
        print(json.dumps(results[-1]), flush=True)
assert all(r['score'] == {'accuracy': r['expected_score']} and not r['error'] for r in results), results
if live:
    (Path(__file__).parent / 'initial-profile.json').write_text(json.dumps(profile, indent=2), encoding='utf-8')
