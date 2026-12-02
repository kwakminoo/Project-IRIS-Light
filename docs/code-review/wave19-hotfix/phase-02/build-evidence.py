"""Build numeric evidence and contract deltas without touching historical results."""
import ast
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess

from measure import ROOT, OUT, schemas

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

before=read(OUT/'context-cost-before.json')
after=read(OUT/'context-cost-after.json')
comparison={'measurement_notes':[
    'Component runner token counts tokenize serialized JSON; these are not additive Harmony provider usage.',
    'Estimated component tokens below are Core rough estimates; never presented as exact tokens.',
    'One paired ordinary-turn sample only. Artifacts workload is not a before/after success comparison.',
    'Resource samples are machine-wide at approximately one-second intervals, not process-only peaks.'
], 'cases':{}, 'ordinary_turn':{}, 'training_eligible':False,
    'provider_component_measurements':read(OUT/'provider-component-tokens.json')}
csv_rows=[]
for case,values in before['cases'].items():
    comparison['cases'][case]={}
    for window,row in values.items():
        target=after['cases'][case][window]
        comparison['cases'][case][window]={'before':row,'after':target}
        csv_rows.append({'case':case,'window':window,'before_schema_tokens':row['schema_tokens'],
            'after_schema_tokens':target['schema_tokens'],'before_schema_bytes':row['schema_bytes'],
            'after_schema_bytes':target['schema_bytes'],'before_visible':len(row['visible']),'after_visible':len(target['visible'])})
for label in ('before','stage2','final'):
    data=read(OUT/f'live-simple-{label}.json')
    calls=[r for r in data['records'] if r['kind']=='model_call']
    logs='\n'.join(p.read_text(encoding='utf-8') for p in (ROOT/'.tmp/iris-benchmark/phase02'/label/'logs').glob('sidecar-*.log'))
    matches=re.findall(r'estimates_by_source=(\{[^\n]+?\}) estimated_schema_tokens=(\d+)',logs)
    rough=ast.literal_eval(matches[-1][0]) if matches else {}
    rough['schemas']=int(matches[-1][1]) if matches else None
    comparison['ordinary_turn'][label]={'actual_input_tokens':calls[0]['input_tokens'],
        'actual_generated_tokens':calls[0]['generated_tokens'],'cached_tokens':calls[0].get('cached_tokens'),
        'finish_reason':calls[0]['finish_reason'],'provider_seconds':calls[0]['elapsed_seconds'],
        'total_seconds':data['seconds'],'model_calls':len(calls),'tool_calls':0,'success':data['answers']==['62'],
        'component_estimated_tokens':rough,'peak_vram_mib':None,'cpu_usage':None,'ram_usage':None}
failed=read(OUT/'live-artifacts-after.json')
calls=[r for r in failed['records'] if r['kind']=='model_call']
comparison['artifact_attempt']={'status':'FAILED: fixture rel_path handling; model invalid optional query bounds',
    'model_calls':len(calls),'native_source_calls':len(failed['calls']),
    'actual_input_tokens':[r['input_tokens'] for r in calls],
    'actual_generated_tokens':[r['generated_tokens'] for r in calls],
    'finish_reasons':[r['finish_reason'] for r in calls],
    'seconds':failed['seconds'],'peak_vram_mib':max(r['gpu_used_mib'] for r in failed['samples']),
    'min_commit_free_gib':min(r['commit_free'] for r in failed['samples'])/2**30,
    'min_ram_free_gib':min(r['ram_free'] for r in failed['samples'])/2**30,
    'unnecessary_original_log_reexecution':sum(c['args'].get('command')=='python emit.py' for c in failed['calls'])>1,
    'final_file_test_passed':failed['verification']['returncode']==0,'context_blocked':any(r['context_overflow'] for r in calls),
    'corrected_gpu_rerun':'FAILED_RESOURCE_GUARD: see corrected_artifact_attempt',
    'cpu_provider_error_recovery':'PASS: four actual installed-Core calls against scripted provider; source tool executed once'}
for name, key, status in (
    ('live-artifacts-verified', 'corrected_artifact_attempt', 'FAILED_RESOURCE_GUARD'),
    ('live-artifact-read', 'focused_artifact_read', 'PASS'),
):
    data=read(OUT/(name+'.json'))
    calls=[r for r in data['records'] if r['kind']=='model_call']
    samples=data['samples']
    comparison[key]={'status':status,'evidence':name+'.json','model_calls':len(calls),
        'actual_input_tokens':[r['input_tokens'] for r in calls],
        'actual_generated_tokens':[r['generated_tokens'] for r in calls],
        'cached_tokens':[r.get('cached_tokens') for r in calls],
        'finish_reasons':[r['finish_reason'] for r in calls],
        'seconds':data['seconds'],'peak_vram_mib':max(r['gpu_used_mib'] for r in samples),
        'min_commit_free_gib':min(r['commit_free'] for r in samples)/2**30,
        'min_ram_free_gib':min(r['ram_free'] for r in samples)/2**30,
        'native_source_calls':len(data.get('calls',[])),
        'artifact_query_calls':2 if key=='focused_artifact_read' else 0,
        'context_blocked':any(r['context_overflow'] for r in calls),
        'cpu_peak_percent':None,'gpu_utilization_peak_percent':None}
    if key=='corrected_artifact_attempt':
        comparison[key]['interrupted_call_not_in_completed_metrics']=True
        comparison[key]['failure']='First call exhausted ordinary 8192 generation cap; next call cancelled at Commit free <8 GiB.'
    else:
        comparison[key]['source_reexecution']=data['source_reexecution']
        comparison[key]['fixture']='Pre-saved synthetic 3000-line log; actual Core/native search and range read.'
write('context-cost-before-after.json',comparison)
with (OUT/'context-cost-before-after.csv').open('w',encoding='utf-8',newline='') as stream:
    writer=csv.DictWriter(stream,fieldnames=csv_rows[0]); writer.writeheader();writer.writerows(csv_rows)

old={r['function']['name']:r['function'] for r in read(OUT/'tool-contract-before.json')}
new={r['function']['name']:r['function'] for r in schemas()}
files=['iris/engine/tool_surface.py','iris/engine/_check_tool_surface.py','iris/engine/_sidecar_main.py','iris/engine/runtime.py',
       'iris/storage/result_artifacts.py','iris/storage/execution_privacy.py','iris/infrastructure/speak_capability.py',
       'tests/test_wave19_hotfix_phase02.py','tests/test_wave17_adaptive_context.py','tests/test_wave18_hotfix3_phase02.py']
write('tool-contract-manifest.json',{'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
    'dirty_worktree':True,'source_sha256':{p:digest(ROOT/p) for p in files},
    'retained':sorted(old.keys() & new.keys()),'new':sorted(new.keys()-old.keys()),'retired':sorted(old.keys()-new.keys()),
    'changed_schemas':[n for n in old.keys() & new.keys() if old[n]['parameters']!=new[n]['parameters']],
    'changed_descriptions':[n for n in old.keys() & new.keys() if old[n]['description']!=new[n]['description']],
    'functions':list(new.values()),'training_eligible':False})

p1=OUT.parent/'phase-01'
cpu={'source':'historical Phase 01 logs, NOT a current hardware measurement',
    'model_max_context':131072,'allocated_context':131072,'core_effective_context':131072,'kv':'q8_0',
    'gpu_layers':'25/25 including output; two overflowing MoE portions',
    'cpu_offload':'partial MoE tensor buffers, not a whole-layer percentage',
    'ps_size_bytes':14393330889,'ps_size_vram_bytes':12792511854,
    'cpu_memory_difference_bytes':14393330889-12792511854,
    'cpu_memory_difference_fraction':(14393330889-12792511854)/14393330889,
    'kv_main_mib':1632,'kv_swa_mib':9.56,'flash_attention':True,'tests':{}}
for cache in ('q4_0','q8_0'):
    directory=p1/('131072-'+cache)
    cpu['tests'][cache]={}
    for name in ('short','long','long-tool-request','long-tool-followup','reload-0','reload-1'):
        path=directory/(name+'.json')
        if path.exists():
            data=read(path)
            cpu['tests'][cache][name]={k:data.get(k) for k in ('prompt_tokens','generated_tokens','seconds','peak_vram_mib','min_commit_free','min_ram_free','finish_reason')}
            cpu['tests'][cache][name]['cached_tokens']=data.get('response',{}).get('usage',{}).get('prompt_tokens_details',{}).get('cached_tokens')
    log=(directory/'server.stderr.log').read_text(encoding='utf-8')
    cpu['tests'][cache]['timing_log_lines']=[line for line in log.splitlines() if 'eval time =' in line or 'load time =' in line or 'loaded tensors' in line]
cpu['causal_cpu_slowdown']='NOT_IDENTIFIED: cache precision, generation length and allocation change together; no controlled CPU-only ablation'
write('cpu-offloading-analysis.json',cpu)
historical=read(p1/'historical-results-hashes.json')
write('historical-results-verification.json',{'reference':'Phase 01 historical-results-hashes.json',
    'unchanged':sum((ROOT/p).exists() and digest(ROOT/p)==value for p,value in historical.items()),
    'different':[p for p,value in historical.items() if not (ROOT/p).exists() or digest(ROOT/p)!=value],
    'note':'The recovery server stdout/stderr are live logs and changed during ongoing server activity; benchmark result files were not edited. This comparison does not prove log prefix preservation.'})
print('numeric evidence and manifest written')
