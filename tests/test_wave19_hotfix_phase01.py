import json
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

import pytest

from iris.context_budget import input_budget
from iris.engine._sidecar_main import _instrument_ollama_context, _local_ollama_probe
from iris.infrastructure.ollama_client import OllamaClient


class Response:
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def __iter__(self):
        yield b'{"message":{"content":"done"},"done":true}\n'


def test_native_gpt_oss_preserves_observed_128k_and_bounds_generation():
    client = OllamaClient('http://127.0.0.1:11437')
    with patch.object(client, 'model_context_length', return_value=131072), \
         patch('iris.infrastructure.runtime_profile.prepare_runtime'), \
         patch.object(client, 'loaded_context_length', return_value=131072), \
         patch('iris.infrastructure.ollama_client.urlopen', return_value=Response()) as send:
        list(client.stream_chat('gpt-oss:20b', [{'role':'user','content':'hello'}]))
    payload = json.loads(send.call_args.args[0].data)
    assert payload['options'] == {'num_ctx':131072, 'num_predict':16384}
    assert payload['think'] == 'high'


def test_native_other_model_keeps_existing_context_policy():
    client = OllamaClient()
    with patch.object(client, 'model_context_length', return_value=131072), \
         patch('iris.infrastructure.ollama_client.urlopen', return_value=Response()) as send:
        list(client.stream_chat('other:20b', []))
    assert json.loads(send.call_args.args[0].data)['options'] == {'num_ctx':64000, 'num_predict':-1}


def test_cold_gpt_oss_observes_server_default_before_budgeting():
    client = OllamaClient('http://127.0.0.1:11437', timeout_sec=180)
    with patch.object(client, 'loaded_context_length', side_effect=[None, 131072]), \
         patch.object(client, '_post_json', return_value={'done':True}) as post:
        assert client.ensure_loaded_context('gpt-oss:20b') == 131072
    payload = post.call_args.args[1]
    assert 'options' not in payload  # The pinned server owns the validated setting.


def test_failed_allocation_is_not_reported_as_model_maximum():
    client = OllamaClient()
    with patch.object(client, 'loaded_context_length', return_value=None), \
         patch.object(client, '_post_json', return_value={'done':True}):
        with pytest.raises(RuntimeError, match='allocation'):
            client.ensure_loaded_context('gpt-oss:20b')


def test_sidecar_cold_probe_loads_only_explicit_local_gpt_oss():
    with patch.object(OllamaClient, 'show_model', return_value={'capabilities':['tools']}), \
         patch.object(OllamaClient, 'ensure_loaded_context', create=True, return_value=131072) as load:
        _local_ollama_probe({'model':'gpt-oss:20b','base_url':'http://127.0.0.1:11437/v1','ollama':True})
        assert load.call_count == 1
        _local_ollama_probe({'model':'other:20b','base_url':'http://127.0.0.1:11437/v1','ollama':True})
        _local_ollama_probe({'model':'gpt-oss:20b-cloud','base_url':'http://127.0.0.1:11437/v1','ollama':True})
        assert load.call_count == 1


@pytest.mark.parametrize('changed', [32768, None])
def test_ordinary_tool_followup_rechecks_gpt_oss_allocation(changed):
    metadata = ModuleType('agent.model_metadata')
    metadata.estimate_messages_tokens_rough = lambda rows: 1
    metadata.estimate_request_tokens_rough = lambda rows, tools=None: 1
    observed = [131072]
    agent = SimpleNamespace(_build_api_kwargs=lambda: {'model':'gpt-oss:20b','messages':[{'role':'user','content':'hello'}]},
                            _iris_ollama_client=SimpleNamespace(loaded_context_length=lambda _: observed[0]))
    with patch.dict(sys.modules, {'agent':ModuleType('agent'),'agent.model_metadata':metadata}):
        _instrument_ollama_context(agent, {'model':'gpt-oss:20b','auto_compact':False}, 131072, True, 'high')
        assert agent._build_api_kwargs()['max_tokens'] == 16384
        observed[0] = changed
        with pytest.raises(RuntimeError, match='allocated_context'):
            agent._build_api_kwargs()


def test_benchmark_worker_uses_scaled_margin_at_128k(tmp_path, monkeypatch):
    from iris.benchmark import providers
    profile = {'model':'gpt-oss:20b','model_digest':'fixture','allocated_context':131072,
               'max_generation_tokens':16384,'max_total_generation_tokens':32768,
               'max_model_calls':2,'max_tool_calls':0,'max_seconds':60,
               'temperature':1.0,'top_p':1.0,'seed':123,'reasoning_effort':'high',
               'concurrency':1,'compression_policy':'off'}
    session = providers.LocalSession({'prompt':'task','tools':[],'profile':profile,'base_url':'http://127.0.0.1:11437'}, tmp_path)
    monkeypatch.setattr(session, 'verify', lambda:None)
    monkeypatch.setattr(providers, 'http_json', lambda *a, **kw: {
        'choices':[{'message':{'content':'ok'},'finish_reason':'stop'}],
        'usage':{'prompt_tokens':112000,'completion_tokens':1}})
    assert input_budget(131072, generation_tokens=16384) == 110592
    with pytest.raises(RuntimeError, match='context window'):
        session.complete([{'role':'user','content':'task'}], [])


@pytest.mark.parametrize('local', [True, False])
def test_verified_local_gpt_oss_does_not_need_cloud_credentials(local):
    from iris.engine import _sidecar_main as sidecar
    captured = {}
    class Capture:
        def __init__(self, **kwargs):
            captured.update(kwargs)
            raise RuntimeError('captured initialization')
    with patch.object(sidecar, '_local_ollama_probe', return_value=(object(), {}) if local else None):
        with pytest.raises(RuntimeError, match='captured initialization'):
            sidecar._run_agent_turn(Capture, [], 'hello', {'model':'gpt-oss:20b','provider':'custom',
                                      'base_url':'http://127.0.0.1:11437/v1' if local else 'https://example.com/v1'})
    assert captured.get('api_key') == ('ollama' if local else None)
