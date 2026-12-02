"""Essential baseline boundaries; no GPU calls."""
import json

import pytest

from iris.benchmark import providers, runner, swe_adapter
from test_wave19_benchmark_provider import profile


def test_explicit_plan_rejects_unknown_and_duplicate_ids():
    datasets = {'ifeval': [{'id': 'a'}, {'id': 'b'}]}
    assert runner.validate_plan(datasets, {'ifeval': ['b']}) == {'ifeval': ['b']}
    for plan in ({'ifeval': ['a', 'a']}, {'ifeval': ['missing']}, {'other': ['a']}):
        with pytest.raises(ValueError):
            runner.validate_plan(datasets, plan)


def test_swe_contract_contains_actions_without_private_answers():
    row = {'prompt': 'Fix the public issue', 'private': {'patch': 'SECRET', 'test_patch': 'SECRET'}}
    prompt = swe_adapter.coding_prompt(row)
    assert prompt.endswith(row['prompt']) and 'SECRET' not in prompt
    assert all(word in prompt for word in ('modify', 'tests', 'patch', 'repository'))


def test_native_artifact_projection_preserves_full_result_and_isolates_tasks(tmp_path):
    task = {'prompt': 'task', 'tools': [{'type': 'function', 'function': {'name': 'read_log',
            'parameters': {'type': 'object'}}}], 'profile': {**profile(), 'result_artifacts': True,
            'max_tool_calls': 8}, 'base_url': 'http://127.0.0.1:11435'}
    session = providers.LocalSession(task, tmp_path / 'one')
    original = {'ok': True, 'stdout': 'x\n' * 3000 + 'ERROR FINAL', 'exit_code': 0}
    calls = []
    value = session.invoke_native('read_log', {}, lambda *a: calls.append(a) or original)
    assert value['artifact_id'] and value['truncated']
    assert session.tool_calls[0]['result'] == original
    query = {'artifact_id': value['artifact_id'], 'operation': 'search', 'field': '/stdout', 'query': 'ERROR'}
    found = session.invoke_native('artifact_read', query, lambda *a: pytest.fail('must not rerun'))
    assert found['data']['matches'][0]['text'] == 'ERROR FINAL' and len(calls) == 1
    other = providers.LocalSession(task, tmp_path / 'two')
    assert other.invoke_native('artifact_read', query, None)['ok'] is False
    assert session.budget.tools == 2


def test_low_commit_guard_refuses_before_any_model_request(tmp_path, monkeypatch):
    p = {**profile(), 'min_commit_free_bytes': 8 * 1024**3}
    session = providers.LocalSession({'prompt': 'task', 'tools': [], 'profile': p,
                                      'base_url': 'http://127.0.0.1:11435'}, tmp_path)
    monkeypatch.setattr(swe_adapter, 'resources', lambda: {'commit_free': 7 * 1024**3})
    monkeypatch.setattr(session, 'verify', lambda: pytest.fail('must not contact provider'))
    with pytest.raises(RuntimeError, match='memory resource gate'):
        session.complete([{'role': 'user', 'content': 'task'}], [])
    assert not session.calls and session.budget.calls == 0


def test_preflight_does_not_confuse_docker_services_with_training(monkeypatch):
    import importlib.util
    from pathlib import Path
    directory = Path(__file__).parents[1] / 'docs/code-review/wave19-hotfix/phase-03'
    monkeypatch.syspath_prepend(str(directory))
    spec = importlib.util.spec_from_file_location('phase03_resume_test', directory / 'resume.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    p = json.loads((directory / 'baseline-profile.json').read_text(encoding='utf-8'))
    state = json.loads((directory / 'environment-before.json').read_text(encoding='utf-8'))
    state['resources']['commit_free'] = 12 * 1024**3
    state['wsl'] = {'docker-desktop': {'returncode': 0, 'candidates': ['python uvicorn app.main:app', 'python multiprocessing.spawn']}}
    assert not module.reasons_for(state, p)
    state['wsl']['docker-desktop']['candidates'].append('python train_qlora.py')
    assert any('training' in reason for reason in module.reasons_for(state, p))
    state['resources']['commit_free'] = 7 * 1024**3
    assert any('Commit' in reason for reason in module.reasons_for(state, p))
