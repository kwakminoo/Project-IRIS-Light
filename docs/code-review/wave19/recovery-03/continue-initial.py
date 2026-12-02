"""Run the existing CLI in checkpoint-sized batches; never repeat a completed pair."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from iris.benchmark.core import digest
from iris.benchmark.runner import code_version

DOC = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--deadline', default='2026-12-02T15:45:00+09:00')
parser.add_argument('--time-budget', type=int, default=19000)
parser.add_argument('--recovery', choices=('recovery-03', 'recovery-04', 'recovery-05'), default='recovery-03')
args = parser.parse_args()
DOC = DOC.parent / args.recovery
deadline = datetime.fromisoformat(args.deadline)
assert deadline.tzinfo is not None
plan = json.loads((DOC / 'continuation-plan.json').read_text(encoding='utf-8'))
profile = json.loads((DOC / 'initial-profile.json').read_text(encoding='utf-8'))
assert code_version() == profile['iris_code_version']
for path, expected in plan['old_files'].items():
    assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected
old = json.loads((ROOT / '.tmp/iris-benchmark/runs/wave19-initial-01/manifest.json').read_text())
done = {(r['benchmark'], r['track'], r['task_id']) for r in plan['skip_completed']}
run = ROOT / '.tmp/iris-benchmark/runs' / plan['new_run']
limits = {'ifeval': 300, 'bfcl': 600, 'tau2': 900, 'swebench': 1800}
jobs = []
for index in range(max(len(p['initial']) for p in old['plans'].values())):
    for benchmark in limits:
        ids = old['plans'][benchmark]['initial']
        if index < len(ids):
            task_id = ids[index]
            tracks = [t for t in (('B', 'C') if index % 2 == 0 else ('C', 'B'))
                      if (benchmark, t, task_id) not in done]
            if tracks:
                jobs.append((benchmark, task_id, tracks))
expected = {(b, t, i) for b, i, tracks in jobs for t in tracks}
assert len(expected) == sum(len(ts) for b, i, ts in jobs) == plan['expected_new_attempts']
commands = []
for benchmark, task_id, tracks in jobs:
    commands.append([sys.executable, '-u', '-m', 'iris.benchmark.runner', '--run-id', plan['new_run'],
                     '--stage', 'initial', '--profile', str(DOC / 'initial-profile.json'), '--allow-pilot',
                     '--time-budget', str(args.time_budget), '--benchmarks', benchmark,
                     '--tracks', *tracks, '--task-ids', task_id])
(DOC / 'initial-commands.json').write_text(json.dumps(commands, indent=2), encoding='utf-8')
print(f"Verified {len(done)} immutable prior records; {len(expected)} unfinished pairs.", flush=True)
for (benchmark, task_id, tracks), command in zip(jobs, commands):
    if all((run / 'items' / (digest([benchmark, t, task_id]) + '.json')).exists() for t in tracks):
        continue
    if (run / 'STOP').exists() or (deadline - datetime.now(deadline.tzinfo)).total_seconds() < limits[benchmark] * len(tracks) + 120:
        print('Stopped at a durable checkpoint: operator request or wall-clock reserve.', flush=True)
        break
    if (run / 'manifest.json').exists():
        command = command + ['--resume']
    subprocess.run(command, cwd=ROOT, check=True)
    shutil.copy2(ROOT / '.tmp/iris-benchmark' / (plan['new_run'].removeprefix('wave19-') + '-source-snapshot.zip'), run / 'source-snapshot.zip')
    results = [json.loads(p.read_text(encoding='utf-8')) for p in (run / 'items').glob('*.json')]
    for r in results:
        if r['failure_type'] in {'PROVIDER', 'SYSTEM', 'EVALUATOR'} or (r['benchmark'] == 'swebench' and r['failure_type'] == 'ENVIRONMENT'):
            raise SystemExit('Stopped at checkpoint for diagnosis: ' + str((r['benchmark'], r['track'], r['task_id'], r['failure_type'])))
    if not all((run / 'items' / (digest([benchmark, t, task_id]) + '.json')).exists() for t in tracks):
        print('CLI time reserve exhausted; unfinished items preserved for resume.', flush=True)
        break
else:
    assert len(list((run / 'items').glob('*.json'))) == len(expected)
    print(f'All {len(expected)} continuation records are durable.', flush=True)
