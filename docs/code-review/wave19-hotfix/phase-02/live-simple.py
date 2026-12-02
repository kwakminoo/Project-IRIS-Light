import json
from pathlib import Path
import sys
import time

from measure import ROOT, OUT, BASE, token_count
from iris.engine._home import engine_python
from iris.engine.runtime import Engine
from iris.engine.types import CancelToken, ChatTranscript, EngineHome, InternalSidecar, StatelessTurn, TurnFinished, TurnFailed
from iris.infrastructure.agent_runtime import iris_agent_home
from iris.infrastructure.iris_agent_client import IrisAgentInferenceTarget

label = sys.argv[1]
home = ROOT/'.tmp/iris-benchmark/phase02'/label
home.mkdir(parents=True,exist_ok=True)
(home/'config.yaml').write_text('model:\n  ollama_num_ctx: 64000\nagent:\n  tool_choice: auto\n',encoding='utf-8')
engine = Engine(InternalSidecar(home=EngineHome(home)),staged_python=engine_python(iris_agent_home()))
records = []
engine.bind_execution_recorder(lambda kind,payload: records.append({'kind':kind,**payload}))
start = time.monotonic()
try:
    turn = StatelessTurn(ChatTranscript.parse([{'role':'user','content':'Compute 27+35. Reply with the integer only. Do not use tools.'}]),
        IrisAgentInferenceTarget('gpt-oss:20b','custom',BASE+'/v1','',ollama=True),CancelToken(),
        speak_surface='home',reasoning_effort='high',auto_compact=True)
    events = list(engine.run_turn(turn))
    answers = [e.text for e in events if isinstance(e,TurnFinished)]
    errors = [str(e.error) for e in events if isinstance(e,TurnFailed)]
    result = {'answers':answers,'errors':errors,'seconds':time.monotonic()-start,
              'records':records,'training_eligible':False}
    (OUT/f'live-simple-{label}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    assert not errors and answers[-1].strip()=='62', result
    print('PASS',label,result['seconds'],[r for r in records if r['kind']=='model_call'])
finally:
    engine.shutdown()
