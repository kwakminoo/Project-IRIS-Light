from types import SimpleNamespace
from unittest.mock import patch

import pytest

from iris.infrastructure.runtime_profile import GPT_OSS, profile_for, profile_endpoint, resource_blockers
from iris.infrastructure.iris_agent_client import resolve_iris_agent_inference


def test_profile_is_model_specific_and_keeps_custom_endpoints():
    assert profile_for('gpt-oss:20b') == GPT_OSS
    assert profile_for('gpt-oss:20b-cloud') is None
    assert profile_for('other:20b') is None
    assert profile_endpoint('gpt-oss:20b', 'http://localhost:11434/v1') == GPT_OSS.endpoint
    assert profile_endpoint('gpt-oss:20b', 'http://remote:11434/v1') == 'http://remote:11434/v1'
    assert profile_endpoint('other:20b', 'http://localhost:11434/v1') == 'http://localhost:11434/v1'
    assert GPT_OSS.configured_context - GPT_OSS.generation_reserve - GPT_OSS.safety_margin == 110592


def test_normal_model_resolution_uses_profile_endpoint():
    assert resolve_iris_agent_inference('gpt-oss:20b').base_url == GPT_OSS.endpoint
    assert resolve_iris_agent_inference('other:20b').base_url.endswith(':11434/v1')


@pytest.mark.parametrize('phase,minimum', [('cold', 24), ('warm', 10), ('inference', 8)])
def test_resource_limits_and_training_evidence(phase, minimum):
    state = dict(commit_free=minimum * 1024**3, ram_free=20 * 1024**3,
                 training=[], observation_errors=[], other_loaded=[], gpu='observed')
    assert resource_blockers(state, phase) == []
    assert resource_blockers(dict(state, commit_free=minimum * 1024**3-1), phase)
    assert resource_blockers(dict(state, training=['123 python train.py IRIS-Model']), phase)
    assert resource_blockers(dict(state, observation_errors=['WSL inaccessible']), phase)


def test_allocation_is_not_invented_and_identity_drift_is_not_verified():
    from iris.infrastructure.runtime_profile import runtime_snapshot
    client = SimpleNamespace(base_url=GPT_OSS.endpoint,
        _get_json=lambda path, **kw: {'version': GPT_OSS.provider_version} if path == '/api/version' else
            {'models': [{'name': GPT_OSS.model, 'digest': GPT_OSS.digest, 'context_length': 131072}]},
        show_model=lambda *a, **kw: {'model_info': {'gptoss.context_length': 131072}, 'details': {'quantization_level': 'MXFP4'}})
    with patch('iris.infrastructure.runtime_profile.server_evidence', return_value={'verified': True, 'runner_verified': True}):
        assert runtime_snapshot(client, GPT_OSS)['status'] == 'VERIFIED'
        client._get_json = lambda path, **kw: {'version': 'changed'} if path == '/api/version' else {'models': []}
        snapshot = runtime_snapshot(client, GPT_OSS)
        assert snapshot['allocated_context'] is None
        assert snapshot['status'] == 'MODEL_UNLOADED'
        assert snapshot['verification'] != 'VERIFIED'


def test_gui_refreshes_loaded_context_and_provider_without_stale_fallback():
    from iris.ui.window.main_window import MainWindow
    from iris.infrastructure.ollama_client import OllamaClient
    win = SimpleNamespace(_settings=SimpleNamespace(ollama_base_url='http://127.0.0.1:11434/v1'))
    with patch.object(OllamaClient, 'context_window_layers', side_effect=['unloaded', 'loaded', 'changed']):
        assert MainWindow._context_layers_for(win, 'other:20b') == 'unloaded'
        assert MainWindow._context_layers_for(win, 'other:20b') == 'loaded'
        win._settings.ollama_base_url = 'http://127.0.0.1:11436/v1'
        assert MainWindow._context_layers_for(win, 'other:20b') == 'changed'


def test_product_turn_serializes_profile_and_default_effort():
    import io
    from iris.engine.runtime import Engine
    from iris.engine.types import StatelessTurn, ChatTranscript, CancelToken
    engine = object.__new__(Engine)
    child = SimpleNamespace(stdin=io.StringIO())
    turn = StatelessTurn(model=resolve_iris_agent_inference('gpt-oss:20b'),
        transcript=ChatTranscript.parse([{'role': 'user', 'content': 'hello'}]), cancel=CancelToken())
    engine._write_turn(child, turn)
    import json
    data = json.loads(child.stdin.getvalue())
    assert data['runtime_profile'] == GPT_OSS.name
    assert data['reasoning_effort'] == 'high'


def test_tooltip_distinguishes_live_allocation_and_previous_usage():
    from iris.ui.widgets.context_ring import context_tooltip
    tip = context_tooltip(model='gpt-oss:20b', effort='high', used=100, window=4096,
        advertised=131072, requested=None, allocated=None, reserve=1024, summary=0,
        memory=None, auto_compact=False, compact_count=0,
        runtime={'status': 'MODEL_UNLOADED', 'profile': GPT_OSS.name, 'endpoint': GPT_OSS.endpoint,
                 'configured_context': 131072},
        last_request={'input_tokens': 400, 'generated_tokens': 30})
    assert 'MODEL_UNLOADED' in tip and '131,072' in tip
    assert '직전 Provider 실제 Usage' in tip and '400' in tip
    assert '안전 여유' in tip and '현재 사용자 입력' in tip


def test_profile_generation_reserves_existing_embedding_endpoints():
    from iris.runtime.model_activity import generation_slot, embedding_slot
    with generation_slot(GPT_OSS.endpoint, related_urls=('http://localhost:11434',)):
        with embedding_slot('http://127.0.0.1:11434') as acquired:
            assert not acquired
    with embedding_slot('http://127.0.0.1:11434') as acquired:
        assert acquired


def test_memory_block_prevents_any_provider_load():
    from iris.infrastructure.runtime_profile import prepare_runtime
    from unittest.mock import Mock
    client = Mock(base_url=GPT_OSS.endpoint.removesuffix('/v1'))
    client.loaded_context_length.return_value = None
    with patch('iris.infrastructure.runtime_profile.check_resources', side_effect=RuntimeError('MEMORY_BLOCKED')):
        with pytest.raises(RuntimeError, match='MEMORY_BLOCKED'):
            prepare_runtime(client, GPT_OSS)
    client.ensure_loaded_context.assert_not_called()


def test_product_selection_prepares_profile_in_existing_sync_worker():
    from iris.ui.workers.iris_agent_workers import IrisAgentModelSyncWorker
    worker = IrisAgentModelSyncWorker('', 'gpt-oss:20b', target=resolve_iris_agent_inference('gpt-oss:20b'))
    with patch('iris.infrastructure.runtime_profile.prepare_runtime', return_value={'status': 'VERIFIED'}) as prepare:
        worker.run()
    assert prepare.call_count == 1


def test_local_profile_side_calls_keep_resource_guard():
    from iris.ui.workers.backend_call import BackendRoute, collect_reply
    route = BackendRoute('agent', 'gpt-oss:20b', target=resolve_iris_agent_inference('gpt-oss:20b'))
    with patch('iris.ui.workers.backend_call._ollama', return_value='title') as local, \
         patch('iris.ui.workers.backend_call._api', side_effect=AssertionError('unguarded API')):
        assert collect_reply(route, [{'role': 'user', 'content': 'title'}]) == 'title'
    assert local.call_args.args[0].base_url == GPT_OSS.endpoint


def test_unloaded_profile_does_not_compact_history_against_temporary_fallback():
    from iris.ui.window.main_window import MainWindow
    window = SimpleNamespace(_context_layers_for=lambda model: SimpleNamespace(effective_loaded=None))
    assert MainWindow._compact_chat_context(window, GPT_OSS.model) is False


@pytest.mark.parametrize('context,rows,status', [
    (None, False, 'MODEL_UNLOADED'), (None, True, 'ALLOCATION_UNSUPPORTED'),
    (4096, True, 'ALLOCATION_MISMATCH'), (131072, True, 'VERIFIED')])
def test_snapshot_distinguishes_allocation_states(context, rows, status):
    from iris.infrastructure.runtime_profile import runtime_snapshot
    client = SimpleNamespace(base_url=GPT_OSS.endpoint,
        _get_json=lambda path, **kw: {'version': GPT_OSS.provider_version} if path == '/api/version' else
            {'models': [{'name': GPT_OSS.model, 'digest': GPT_OSS.digest, 'context_length': context}] if rows else []},
        show_model=lambda *a, **kw: {'model_info': {'gptoss.context_length': 131072}, 'details': {'quantization_level': 'MXFP4'}})
    with patch('iris.infrastructure.runtime_profile.server_evidence', return_value={'verified': True, 'runner_verified': True}):
        assert runtime_snapshot(client, GPT_OSS)['status'] == status


@pytest.mark.parametrize('version,digest,verified', [
    ('changed', GPT_OSS.digest, True), (GPT_OSS.provider_version, 'changed', True),
    (GPT_OSS.provider_version, GPT_OSS.digest, False)])
def test_changed_runtime_cannot_load_or_claim_validation(version, digest, verified):
    from iris.infrastructure.runtime_profile import _prepare_runtime
    from unittest.mock import Mock
    client = Mock(base_url=GPT_OSS.endpoint.removesuffix('/v1'))
    client.loaded_context_length.return_value = None
    client._get_json.side_effect = lambda path: {'version': version} if path == '/api/version' else {'models': []}
    client.list_models.return_value = [SimpleNamespace(name=GPT_OSS.model, digest=digest)]
    with patch('iris.infrastructure.runtime_profile.check_resources'), \
         patch('iris.system.ollama_server.is_ollama_running', return_value=True), \
         patch('iris.infrastructure.runtime_profile.server_evidence', return_value={'verified': verified}):
        with pytest.raises(RuntimeError):
            _prepare_runtime(client, GPT_OSS)
    client.ensure_loaded_context.assert_not_called()


def test_existing_verified_provider_is_reused_and_post_load_guard_runs():
    from iris.infrastructure.runtime_profile import _prepare_runtime
    from unittest.mock import Mock
    client = Mock(base_url=GPT_OSS.endpoint.removesuffix('/v1'))
    client.loaded_context_length.return_value = None
    client._get_json.side_effect = lambda path: {'version': GPT_OSS.provider_version} if path == '/api/version' else {'models': []}
    client.list_models.return_value = [SimpleNamespace(name=GPT_OSS.model, digest=GPT_OSS.digest)]
    with patch('iris.infrastructure.runtime_profile.check_resources') as guard, \
         patch('iris.system.ollama_server.is_ollama_running', return_value=True), \
         patch('iris.system.ollama_server.ensure_ollama_running') as start, \
         patch('iris.infrastructure.runtime_profile.server_evidence', return_value={'verified': True}), \
         patch('iris.infrastructure.runtime_profile.runtime_snapshot', return_value={'status': 'VERIFIED'}):
        assert _prepare_runtime(client, GPT_OSS)['status'] == 'VERIFIED'
    assert [c.args[1] for c in guard.call_args_list] == ['cold', 'inference']
    start.assert_not_called()
    client.ensure_loaded_context.assert_called_once_with(GPT_OSS.model)


def test_provider_start_environment_is_process_local(monkeypatch):
    import os
    from iris.system.ollama_server import start_ollama_server
    monkeypatch.setenv('OLLAMA_CONTEXT_LENGTH', '32768')
    with patch('iris.system.ollama_server.subprocess.Popen') as start:
        assert start_ollama_server(executable='C:/test/ollama.exe', environment={'OLLAMA_CONTEXT_LENGTH': '131072'})
    assert start.call_args.kwargs['env']['OLLAMA_CONTEXT_LENGTH'] == '131072'
    assert os.environ['OLLAMA_CONTEXT_LENGTH'] == '32768'


def test_runtime_preparation_remains_qt_free_in_sidecar(tmp_path):
    import subprocess, sys
    code = '''
import sys
sys.modules['PyQt6'] = None
from unittest.mock import Mock, patch
from iris.infrastructure.runtime_profile import prepare_runtime, GPT_OSS
client = Mock(base_url=GPT_OSS.endpoint)
client.loaded_context_length.return_value = None
with patch('iris.infrastructure.runtime_profile.check_resources', side_effect=RuntimeError('GUARD_REACHED')):
    try:
        prepare_runtime(client, GPT_OSS)
    except RuntimeError as exc:
        assert str(exc) == 'GUARD_REACHED', str(exc)
'''
    result = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr


def test_history_embedding_follows_selected_managed_provider():
    from iris.ui.window.main_window import MainWindow
    from unittest.mock import Mock
    window = SimpleNamespace(_runs=SimpleNamespace(running_count=lambda: 0), _history_embed_worker=None,
        _db=None, _iris_wiki=None, _settings=SimpleNamespace(ollama_base_url='http://127.0.0.1:11434/v1'),
        _chat=SimpleNamespace(current_model=lambda: GPT_OSS.model), _live_activity=Mock())
    with patch('iris.ui.window.main_window.HistoryEmbedWorker') as worker:
        MainWindow._kick_history_embed(window)
    assert worker.call_args.args[2] == GPT_OSS.endpoint


def test_allocation_mismatch_is_reloaded_then_observed():
    from iris.infrastructure.ollama_client import OllamaClient
    client = OllamaClient(GPT_OSS.endpoint)
    with patch.object(client, 'loaded_context_length', side_effect=[32768, 131072]), \
         patch.object(client, '_post_json', return_value={'done': True}) as post:
        assert client.ensure_loaded_context(GPT_OSS.model, requested=131072) == 131072
    assert post.call_args.args[1]['options']['num_ctx'] == 131072


@pytest.mark.parametrize('error,status', [
    (RuntimeError('MEMORY_BLOCKED'), 'MEMORY_BLOCKED'),
    (ImportError('missing optional package'), 'RUNTIME_BLOCKED')])
def test_sidecar_preparation_failure_clears_loading_state(error, status):
    from iris.engine._sidecar_main import _local_ollama_probe
    with patch('iris.infrastructure.runtime_profile.prepare_runtime', side_effect=error), \
         patch('iris.engine._sidecar_main._emit') as emit:
        with pytest.raises(type(error)):
            _local_ollama_probe(dict(model=GPT_OSS.model, base_url=GPT_OSS.endpoint,
                                    ollama=True, runtime_profile=GPT_OSS.name))
    assert [call.args[0]['status'] for call in emit.call_args_list] == ['MODEL_LOADING', status]


@pytest.mark.parametrize('names,blocked', [
    (['nomic-embed-text:latest'], False),
    (['gpt-oss:20b'], True),
    (['nomic-embed-text:latest', 'gpt-oss:20b'], True),
])
def test_other_provider_embeddings_do_not_block_local_chat(names, blocked):
    from iris.infrastructure.runtime_profile import observe_resources
    with patch('iris.benchmark.swe_adapter.resources', return_value={
             'commit_free': 32 * 1024**3, 'ram_free': 20 * 1024**3}), \
         patch('psutil.process_iter', return_value=[]), \
         patch('iris.infrastructure.runtime_profile.subprocess.check_output',
               side_effect=lambda args, **kw: 'GPU observed' if args[0] == 'nvidia-smi' else b''), \
         patch('iris.system.ollama_server.is_ollama_running',
               side_effect=lambda url: url.endswith(':11434')), \
         patch('iris.infrastructure.ollama_client.OllamaClient._get_json',
               return_value={'models': [{'name': name} for name in names]}):
        state = observe_resources(GPT_OSS.endpoint)
    assert bool(state['other_loaded']) is blocked
    assert bool(resource_blockers(state, 'cold')) is blocked
    assert resource_blockers(dict(state, commit_free=0), 'cold')


def test_resource_busy_preflight_reaches_user_as_actionable_error():
    from iris.engine._sidecar_main import _run_agent_turn
    from iris.engine._sidecar import parse_turn_event
    detail = 'RESOURCE_BUSY: another Ollama server has loaded models'
    with patch('iris.engine._sidecar_main._local_ollama_probe', side_effect=RuntimeError(detail)), \
         patch('iris.engine._sidecar_main._fail') as fail:
        _run_agent_turn(object, [], 'hello', {})
    fail.assert_called_once_with('resource_busy', detail)
    event = parse_turn_event({'t': 'fail', 'code': 'resource_busy', 'detail': detail})
    assert '다른 로컬 모델' in event.error.user_message
    assert '알 수 없는' not in event.error.user_message
