"""Measure saved reproducible inputs, never issue model calls."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from iris.context_budget import context_breakdown
from iris.runtime.chat_context import active_messages
from iris.runtime.attachment_context import inference_messages
from iris.storage.database import Database
from iris.storage.conversations import list_messages
from iris.ui.widgets.context_ring import estimate_messages_tokens
from iris.engine._sidecar_main import _TOOL_RESULT_POLICY

OUT = Path(__file__).parent
a = json.loads((OUT / 'product-A.json').read_text(encoding='utf-8'))
b = json.loads((OUT / 'product-B-fields.json').read_text(encoding='utf-8'))
db = Database(Path(a['sandbox']) / 'iris.db')
run = a['turns'][0]['run']
cid = run['conversation_id']
source = list_messages(db, cid)
before = [{'role': row.role, 'content': row.content} for row in source[:-1]]
after = active_messages(db, cid)[:-1]
request = next(e['payload']['payload'] for e in a['turns'][0]['events'] if e['type'] == 'model_input')
systems = [row for row in request['messages'] if row['role'] == 'system']
schema = estimate_messages_tokens([{'role': 'system', 'content': json.dumps(request.get('tools', []), ensure_ascii=False)}])
before = systems + inference_messages(before)
after = systems + inference_messages(after)
parts_before = context_breakdown(before, estimate_messages_tokens, protocol=_TOOL_RESULT_POLICY)
parts_after = context_breakdown(after, estimate_messages_tokens, protocol=_TOOL_RESULT_POLICY)
values = {key: {'before': parts_before[key], 'after': parts_after[key],
                'delta': parts_after[key]-parts_before[key]} for key in parts_before}
values['schema'] = dict(before=schema, after=schema, delta=0)
values['total'] = dict(before=estimate_messages_tokens(before)+schema,
                       after=estimate_messages_tokens(after)+schema,
                       delta=estimate_messages_tokens(after)-estimate_messages_tokens(before))
events = [e for turn in b['turns'] for e in turn['events']]
result = dict(method='GUI chars/3 + message overhead estimates; captured schemas serialized and counted with the same estimator. '
                    'Synthetic long-log replay; component estimates are not exact provider usage.',
              scenario='A saved history at first continuation; final assistant response excluded',
              tokens=values, summary_calls=0, before_actual_model_calls=None,
              scenario_a_actual=[e['payload'] for e in a['turns'][0]['events'] if e['type'] == 'model_call'],
              scenario_b_model_calls=sum(e['type'] == 'model_call' for e in events),
              scenario_b_tool_attempts=sum(e['type'] == 'tool_result' for e in events),
              scenario_b_source_successes=sum(e['type']=='tool_result' and e['payload'].get('ok') is True
                                            and e['payload'].get('action')=='local.read_file' for e in events),
              scenario_b_artifact_reads=sum(e['type']=='tool_result' and e['payload'].get('ok') is True
                                           and e['payload'].get('action')=='artifact.read' for e in events))
db.close()
(OUT / 'token-costs.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(values, ensure_ascii=False, indent=2))
