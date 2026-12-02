"""Run with the installed Core interpreter; inspect actual compressor recalibration."""
import json
from pathlib import Path
import sys
import importlib.util

root = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(root))
from agent.safe_worker_policy import _bind_safe_worker_policy
_bind_safe_worker_policy(safe_mode=True, ignore_user_config=True, config={
    'model':{'ollama_num_ctx':64000}, 'agent':{'tool_choice':'auto'}, 'compression':{'enabled':True}})
spec = importlib.util.spec_from_file_location('_iris_core_state', root/'iris/engine/_sidecar_main.py')
sidecar = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = sidecar
spec.loader.exec_module(sidecar)
from iris.infrastructure.ollama_client import OllamaClient
client = OllamaClient('http://127.0.0.1:11437')
raw = {'model':'gpt-oss:20b','base_url':client.base_url+'/v1','ollama':True,
       'messages':[{'role':'user','content':'hello'}],'reasoning_effort':'high','allowed_actions':[],'auto_compact':True}
agent = sidecar._agent_class()(model=raw['model'], provider='custom',base_url=raw['base_url'],api_key='ollama',
                              quiet_mode=True,skip_memory=True,skip_context_files=True,skip_background_review=True)
before = {'context':agent.context_compressor.context_length,'threshold':agent.context_compressor.threshold_tokens,
          'configured_num_ctx':agent._ollama_num_ctx}
sidecar._install_iris_engine_tools(agent, surface='home', bridge_context=raw,
                                  ollama_probe=(client,client.show_model(raw['model'])))
after = {'context':agent.context_compressor.context_length,'threshold':agent.context_compressor.threshold_tokens,
         'request_num_ctx':agent._ollama_num_ctx,'compression_enabled':agent.compression_enabled,
         'loaded_context':client.loaded_context_length(raw['model'])}
assert after['context'] == after['loaded_context'] == 131072 and after['request_num_ctx'] is None
assert after['threshold'] > before['threshold'] and after['threshold'] < 131072
Path(sys.argv[1]).write_text(json.dumps({'before':before,'after':after},indent=2),encoding='utf-8')
print(json.dumps(after))
