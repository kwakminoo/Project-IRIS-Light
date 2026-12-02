"""Tokenize saved synthetic payload components without performing inference."""
import json
from measure import OUT, token_count

result = {'method':'Actual runner tokenizer on each privacy-safe saved JSON group; not additive Harmony usage. Omitted captures exclude private reasoning and are not the full original payload.',
          'training_eligible':False, 'cases':{}}
for name in ('live-simple-before', 'live-simple-final', 'live-artifact-read'):
    data=json.loads((OUT/(name+'.json')).read_text(encoding='utf-8'))
    calls=[]
    for record in data['records']:
        if record['kind'] != 'model_input':
            continue
        payload=record['payload']
        row={'capture_status':record['capture_metadata']['storage_status'],
             'provider_usage':'See corresponding model_call; component serialization is not the provider chat template.'}
        for role in ('system','user','assistant','tool'):
            messages=[m for m in payload.get('messages',[]) if m.get('role')==role]
            row[role+'_serialized_tokens']=token_count(json.dumps(messages,ensure_ascii=False)) if messages else 0
        row['tools_serialized_tokens']=token_count(json.dumps(payload.get('tools',[]),ensure_ascii=False))
        calls.append(row)
    result['cases'][name]=calls
(OUT/'provider-component-tokens.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result))
