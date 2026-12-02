"""Independent synthetic provider/component evidence; never a training exporter."""
import importlib.util
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from iris.benchmark.providers import http_json
from iris.engine.tool_surface import assemble_iris_model_tools
from iris.infrastructure.speak_capability import engine_tool_bindings

OUT = Path(__file__).parent
BASE = 'http://127.0.0.1:11437'
CASES = {'chat':'Explain why the sky is blue.', 'email':'Find my recent email messages.',
         'calendar':'내일 일정 확인', 'file':'Read a local file.', 'pdf':'Analyze this PDF document.',
         'ide':'Edit code and run tests in the project.', 'terminal':'Run a terminal command.',
         'web':'Search the web for documentation.', 'memory':'기억과 위키 검색',
         'mixed':'Find email then check calendar and write a file.'}

def token_count(text):
    state = json.loads((ROOT/'.tmp/iris-benchmark/gpt-oss-128k-runtime.json').read_text(encoding='utf-8-sig'))
    log = (Path(state['evidence_directory'])/'server.stderr.log').read_text(encoding='utf-8')
    port = re.findall(r'listening on http://127.0.0.1:(\d+)',log)[-1]
    return len(http_json('http://127.0.0.1:'+port, '/tokenize', {'content':text,'add_special':False},timeout=30)['tokens'])

def schemas(surface='home'):
    return [{'type':'function','function':{'name':r.model_name,'description':r.description,
             'parameters':dict(r.input_schema)}} for r in engine_tool_bindings(surface)]

def main():
    label = sys.argv[1]
    count = (lambda text: None) if '--offline' in sys.argv else token_count
    result = {'component_token_method':('NOT_RUN: runner unloaded for resource conflict' if '--offline' in sys.argv else
              'actual runner tokenizer of serialized JSON; NOT additive provider usage'),
              'training_eligible':False,'cases':{}}
    tools = schemas()
    for name, request in CASES.items():
        result['cases'][name] = {}
        for window in (8192,131072):
            visible, deferred, _ = assemble_iris_model_tools(tools,context_length=window,user_message=request)
            result['cases'][name][str(window)] = {'schema_tokens':count(json.dumps(visible,ensure_ascii=False)),
                'schema_bytes':len(json.dumps(visible,ensure_ascii=False).encode()),
                'visible':[r['function']['name'] for r in visible], 'deferred':len(deferred)}
    result['all_schemas_tokens'] = count(json.dumps(tools,ensure_ascii=False))
    (OUT/f'context-cost-{label}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/f'tool-contract-{label}.json').write_text(json.dumps(tools,ensure_ascii=False,indent=2),encoding='utf-8')
    print(label, 'chat schemas',result['cases']['chat'])

if __name__ == '__main__':
    main()
