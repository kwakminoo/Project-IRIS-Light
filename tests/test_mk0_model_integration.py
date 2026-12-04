from types import SimpleNamespace
from unittest.mock import patch
import sys

import pytest
from iris.engine import _sidecar_main as sidecar


@pytest.mark.parametrize('model,family,expected', [
    ('gpt-oss:phase02-32k', 'gpt-oss', 'high'),
    ('custom-trained:32k', 'gpt-oss', 'high'),
    ('other:32k', 'llama', None),
])
def test_gpt_oss_alias_keeps_requested_reasoning_effort(model, family, expected):
    agent = SimpleNamespace(_ollama_num_ctx=32768, compression_enabled=False)
    client = SimpleNamespace(openai_context_budget=lambda *a, **kw: (32768,32768,32768,True))
    modules = {'model_tools':SimpleNamespace(),
               'hermes_constants':SimpleNamespace(resolve_reasoning_config=lambda *a: {'effort':'medium'}),
               'hermes_cli.config':SimpleNamespace(load_config_readonly=lambda: {})}
    with patch.dict(sys.modules, modules), patch.object(sidecar, '_guard_native_tool_refresh'), \
         patch.object(sidecar, '_guard_hermes_registry_dispatch'), \
         patch.object(sidecar, '_instrument_ollama_context', return_value=None) as instrument:
        sidecar._install_iris_engine_tools(agent, bridge_context={'model':model,'reasoning_effort':'high'},
            ollama_probe=(client,{'capabilities':['completion','tools','thinking'],'details':{'family':family}}))
    assert instrument.call_args.args[4] == expected

@pytest.mark.parametrize('family,expected', [('gpt-oss','high'),('llama',None)])
def test_model_picker_effort_uses_local_model_family(family, expected):
    from iris.ui.window.main_window import MainWindow
    window = SimpleNamespace(_settings=SimpleNamespace(ollama_base_url='http://127.0.0.1:11438/v1'),
        _is_cloud_model=lambda model: False,
        _db=SimpleNamespace(get_preference=lambda key, default: 'high'))
    with patch('iris.infrastructure.ollama_client.OllamaClient.show_model', return_value={'details':{'family':family}}):
        assert MainWindow._reasoning_effort_for(window,'custom-trained:32k') == expected

@pytest.mark.parametrize('local,key,expected', [(True,'','ollama'),(False,'',None),(True,'explicit','explicit')])
def test_local_model_alias_credentials_follow_verified_provider(local,key,expected):
    captured={}
    class Capture:
        def __init__(self, **kwargs):
            captured.update(kwargs)
            raise RuntimeError('captured initialization')
    with patch.object(sidecar,'_local_ollama_probe',return_value=(object(),{}) if local else None):
        with pytest.raises(RuntimeError,match='captured initialization'):
            sidecar._run_agent_turn(Capture,[],'hello',{'model':'custom-trained:32k','provider':'custom',
                'base_url':'http://127.0.0.1:11437/v1' if local else 'https://example.com/v1','api_key':key})
    assert captured.get('api_key')==expected

def test_worker_preserves_selected_effort_for_local_alias():
    from iris.ui.workers.iris_agent_workers import IrisAgentChatWorker
    from iris.infrastructure.iris_agent_client import resolve_iris_agent_inference
    from iris.engine.types import TurnFinished
    captured=[]
    def turn(value):
        captured.append(value)
        yield TurnFinished('ok')
    engine=SimpleNamespace(run_turn=turn)
    target=resolve_iris_agent_inference('custom-trained:32k')
    worker=IrisAgentChatWorker(target.model,[{'role':'user','content':'hello'}],target=target,reasoning_effort='high')
    with patch('iris.ui.workers.iris_agent_workers.shared_engine',return_value=engine):
        worker._run_internal()
    assert captured[0].reasoning_effort=='high'
