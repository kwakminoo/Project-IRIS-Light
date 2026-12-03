"""Raw evaluator evidence must survive both success and process failure."""
import json
import subprocess

import pytest

from iris.benchmark import runner, swe_adapter


def test_empty_adapter_error_is_not_a_completed_model_failure(monkeypatch, tmp_path):
    from types import SimpleNamespace
    monkeypatch.setattr(swe_adapter, 'resources', lambda: {})
    monkeypatch.setattr(runner.subprocess, 'run', lambda *a, **k:
                        subprocess.CompletedProcess(a, 0, '30, 1, 16000, 0', ''))
    monkeypatch.setattr(runner.shutil, 'disk_usage', lambda *a: SimpleNamespace(free=200 * 1024**3))
    monkeypatch.setattr(runner, 'official', lambda *a, **k:
                        {'score': None, 'success': False, 'error': ''})
    args = SimpleNamespace(run_id='empty-error', stage='essential', code_version='fixed',
        sources_manifest={'tau2': {'revision': 'fixed'}}, eval_python='unused', engine_python='unused')
    profile = {'model': 'gpt-oss:20b', 'model_digest': 'fixed', 'base_url': 'http://127.0.0.1:11437', 'max_seconds': 60}
    result = runner.run_item(args, 'tau2', {'id': 'case', 'category': 'airline'}, 'C', profile, tmp_path)
    assert result['score'] is None
    assert result['status'] == 'BLOCKED' and result['failure_type'] == 'SYSTEM'


def test_native_response_deadline_is_a_nonempty_timeout():
    import queue
    from types import SimpleNamespace
    from iris.benchmark.core import classify_failure
    from iris.benchmark.native_driver import NativeStepDriver

    session = SimpleNamespace(budget=SimpleNamespace(remaining_seconds=lambda: 1))
    driver = NativeStepDriver(session, 'unused')
    driver.pending = 1
    driver.replies['call'] = queue.Queue()

    def expired(**kwargs):
        raise queue.Empty

    driver.responses = SimpleNamespace(get=expired)
    with pytest.raises(TimeoutError, match='time budget exceeded') as caught:
        driver.next([{'role': 'tool', 'tool_call_id': 'call', 'content': '{}'}], [])
    assert classify_failure(caught.value) == 'TIMEOUT'


@pytest.mark.parametrize('error,diff_exit,graded', [
    ('model call or generation budget exceeded', 0, True),
    ('task time budget exceeded', 0, True),
    ('Stopped after 10 tool errors in one turn: run_command - tool returned ok=false', 0, True),
    ('Docker repository setup failed', 0, False),
    ('model call or generation budget exceeded', 1, False),
])
def test_swe_grades_captured_patch_after_generation_limit(monkeypatch, tmp_path, error, diff_exit, graded):
    import hashlib
    import sys
    from types import SimpleNamespace

    spec = tmp_path / 'spec.json'
    spec.write_text('{}', encoding='utf-8')
    removed, predictions = [], []
    container = SimpleNamespace(id='isolated', exec_run=lambda args, **k:
        SimpleNamespace(exit_code=diff_exit if 'diff' in args else 0, output=b''),
        remove=lambda **k: removed.append(True))
    client = SimpleNamespace(info=lambda: {'OSType': 'linux', 'MemTotal': 32 * 1024**3},
        images=SimpleNamespace(get=lambda name: SimpleNamespace(id='fixed', attrs={})),
        containers=SimpleNamespace(run=lambda *a, **k: container))
    monkeypatch.setitem(sys.modules, 'docker', SimpleNamespace(from_env=lambda: client))
    monkeypatch.setattr(swe_adapter, 'resources', lambda: {'disk_free': 200 * 1024**3, 'commit_free': 32 * 1024**3})

    def stopped(*args):
        raise RuntimeError(error)

    session = SimpleNamespace(iris=stopped, calls=[], tool_calls=[], internal_tool_calls=[])
    monkeypatch.setattr(swe_adapter, 'LocalSession', lambda *a: session)
    def grade(spec, prediction, *args):
        predictions.append(prediction)
        return {'completed': True, 'resolved': False}
    monkeypatch.setattr(swe_adapter, 'grade_in_linux', grade)
    request = {'row': {'id': 'case', 'prompt': 'Public issue', 'private': {'base_commit': 'base'}},
        'workspace': str(tmp_path), 'run_id': 'limits', 'track': 'C', 'engine_python': 'unused',
        'base_url': 'http://127.0.0.1:11437', 'profile': {'max_seconds': 1800, 'swe_specs': {'case': {
            'image_id': 'fixed', 'image': 'fixed', 'spec_path': str(spec),
            'spec_sha256': hashlib.sha256(spec.read_bytes()).hexdigest()}}}}
    result = swe_adapter.run(request)
    assert removed == [True]
    assert bool(predictions) is graded
    if graded:
        assert result['score'] == {'resolved': 0}
        assert result['generation_error'] == error and 'error' not in result
        assert json.loads((tmp_path / 'prediction.json').read_text())['model_patch'] == ''
    else:
        assert result['score'] is None and result['error'] == error


@pytest.mark.parametrize('boundary', ['official', 'swe'])
@pytest.mark.parametrize('returncode', [0, 1])
def test_evaluator_preserves_complete_output(monkeypatch, tmp_path, boundary, returncode):
    stdout = json.dumps({'completed': True, 'resolved': False})
    stderr = 'first diagnostic\n' + 'x' * 7000 + '\nlast diagnostic'
    module = runner if boundary == 'official' else swe_adapter
    monkeypatch.setattr(module, 'bounded_process', lambda *a, **k:
                        subprocess.CompletedProcess(a, returncode, stdout, stderr))
    monkeypatch.setattr(swe_adapter.subprocess, 'run', lambda *a, **k: None)
    request = {'workspace': str(tmp_path), 'run_id': 'evidence-test', 'track': 'C',
               'profile': {'swe_evaluator_image': 'sha256:fixed'}}
    def execute():
        return (runner.official('python', request) if boundary == 'official' else
                swe_adapter.grade_in_linux({}, {}, request, tmp_path, 'sha256:instance', 60))
    if returncode:
        with pytest.raises(RuntimeError, match='official evaluator failed'):
            execute()
    else:
        assert execute() == json.loads(stdout)
    prefix = 'official' if boundary == 'official' else 'swe-evaluator'
    assert (tmp_path / f'{prefix}.stdout.log').read_text(encoding='utf-8') == stdout
    assert (tmp_path / f'{prefix}.stderr.log').read_text(encoding='utf-8') == stderr
