"""Freeze the 60-task selection and local evidence without invoking a model."""
import hashlib
import json
import subprocess
import sys
import zipfile
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
from iris.benchmark.core import atomic_json, select_tasks
from iris.benchmark.runner import code_version, validate_plan
from iris.benchmark.providers import http_json
from iris.benchmark.swe_adapter import CODING_CONTRACT, resources


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def environment():
    import psutil
    processes = []
    for p in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            name = p.info['name'] or ''
            command = ' '.join(p.info['cmdline'] or [])
            if name.lower() in ('ollama.exe', 'llama-server.exe') or (
                    name.lower().startswith('python') and any(s in command.lower() for s in ('train', 'qlora', 'accelerate'))):
                row = {'pid': p.pid, 'name': name, 'command': command}
                if name.lower() == 'ollama.exe':
                    row['environment'] = {k: v for k, v in p.environ().items() if k in (
                        'OLLAMA_CONTEXT_LENGTH', 'OLLAMA_KV_CACHE_TYPE', 'OLLAMA_NUM_PARALLEL',
                        'OLLAMA_MAX_LOADED_MODELS', 'OLLAMA_NO_CLOUD', 'OLLAMA_FLASH_ATTENTION', 'CUDA_MODULE_LOADING')}
                processes.append(row)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    wsl = {}
    for distro in ('Ubuntu', 'docker-desktop'):
        p = subprocess.run(['wsl', '-d', distro, '--', 'sh', '-c', 'ps -ef'], capture_output=True, timeout=20)
        text = p.stdout.decode('utf-8', errors='replace')
        wsl[distro] = {'returncode': p.returncode, 'candidates': [line for line in text.splitlines()
            if any(s in line.lower() for s in ('python', 'train', 'qlora', 'accelerate'))]}
    servers = {str(port): {'ps': http_json(f'http://127.0.0.1:{port}', '/api/ps'),
                          'version': http_json(f'http://127.0.0.1:{port}', '/api/version')}
               for port in (11434, 11436, 11437)}
    show = http_json('http://127.0.0.1:11437', '/api/show', {'model': 'gpt-oss:20b'})
    return {'observed_at': datetime.now(timezone(timedelta(hours=9))).isoformat(),
            'resources': resources(), 'processes': processes, 'wsl': wsl, 'servers': servers,
            'show': show, 'gpu': subprocess.check_output(['nvidia-smi'], text=True),
            'training_eligible': False}


def main():
    if (OUT / 'selection.json').exists():
        raise SystemExit('Already frozen; do not replace selection or profile in place.')
    datasets = {b: read(ROOT / '.tmp/iris-benchmark/datasets' / (b + '.json'))
                for b in ('ifeval', 'bfcl', 'tau2', 'swebench')}
    old = read(ROOT / '.tmp/iris-benchmark/runs/wave19-initial-01/manifest.json')['plans']
    seen = {b: set() for b in datasets}
    for file in (ROOT / '.tmp/iris-benchmark/runs').glob('*/items/*.json'):
        row = read(file)
        if row.get('benchmark') in seen:
            seen[row['benchmark']].add(row['task_id'])
    plans, cohorts = {b: [] for b in datasets}, {b: {} for b in datasets}

    def choose(benchmark, categories, linked, independent):
        rows = [r for r in datasets[benchmark] if categories is None or r['category'] in categories]
        eligible = [r for r in rows if r['id'] in old[benchmark]['initial']]
        independent += max(0, linked - len(eligible))
        linked = min(linked, len(eligible))
        for cohort, count, candidates in (
            ('linked', linked, eligible),
            ('independent', independent, [r for r in rows if r['id'] not in seen[benchmark]])):
            selected = select_tasks(candidates, count, seed=1903)
            assert len(selected) == count
            for row in selected:
                plans[benchmark].append(row['id'])
                cohorts[benchmark][row['id']] = cohort

    choose('ifeval', None, 5, 5)
    for categories in ({'simple_python'}, {'parallel', 'parallel_multiple'},
                       {'multi_turn_base', 'multi_turn_miss_func', 'multi_turn_miss_param', 'multi_turn_long_context'},
                       {'simple_java', 'simple_javascript', 'multiple'}, {'irrelevance', 'live_irrelevance'}):
        choose('bfcl', categories, 3, 3)
    for category in ('airline', 'retail', 'telecom'):
        choose('tau2', {category}, 2, 3)
    historical_profile = read(ROOT / 'docs/code-review/wave19/recovery-05/initial-profile.json')
    plans['swebench'] = sorted(old['swebench']['initial'])
    assert set(plans['swebench']) <= set(historical_profile['swe_specs'])
    cohorts['swebench'] = {i: 'linked' for i in plans['swebench']}
    assert {b: len(ids) for b, ids in plans.items()} == {'ifeval': 10, 'bfcl': 30, 'tau2': 15, 'swebench': 5}
    validate_plan(datasets, plans)
    selection = {'benchmarks': plans, 'cohorts': cohorts, 'seed': 1903, 'unique_tasks': 60,
        'track_tasks': 120, 'selection_rule': 'Category-stratified deterministic selection using IDs only; no scores inspected.',
        'swe_limit': 'Only the five already prepared Linux images; linked cohort only, no new image builds.',
        'excluded_bfcl': ['web_search_base', 'web_search_no_snippet', 'memory_vector', 'format_sensitivity'],
        'category_counts': {b: dict(Counter(r['category'] for r in datasets[b] if r['id'] in plans[b])) for b in datasets}}
    profile = read(OUT.parent / 'phase-01/verified-profile.json')
    profile.update(iris_code_version=code_version(), result_artifacts=True, min_commit_free_bytes=8 * 1024**3,
        run_budget_source='pilot_runner', quality_scope='Essential development subset, not an official leaderboard score',
        keep_alive_default='30m', swe_specs=historical_profile['swe_specs'],
        swe_evaluator_image=historical_profile['swe_evaluator_image'],
        coding_contract=CODING_CONTRACT, compression_policy='off', training_eligible=False,
        seed_determinism='UNVERIFIED', cloud_fallback=False)
    atomic_json(OUT / 'environment-before.json', environment())
    atomic_json(OUT / 'baseline-profile.json', profile)
    atomic_json(OUT / 'selection.json', selection)
    hashes = {str(p.relative_to(ROOT)): sha(p) for p in (ROOT / 'docs/code-review/wave19').rglob('*')
              if p.is_file() and p.suffix in ('.json', '.jsonl', '.csv', '.md')}
    atomic_json(OUT / 'historical-hashes.json', hashes)
    previous = read(OUT.parent / 'phase-02/tool-contract-manifest.json')['source_sha256']
    atomic_json(OUT / 'phase02-hash-reuse.json', {name: {'expected': expected, 'actual': sha(ROOT / name),
        'unchanged': sha(ROOT / name) == expected} for name, expected in previous.items()})
    sources = [p for base in ('iris', 'vendor/iris-agent-core') for p in (ROOT / base).rglob('*.py')]
    with zipfile.ZipFile(ROOT / '.tmp/iris-benchmark/phase03-source.zip', 'x', zipfile.ZIP_DEFLATED) as archive:
        for p in sources:
            archive.write(p, p.relative_to(ROOT))
    atomic_json(OUT / 'source-identity.json', {'head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
        'code_version': code_version(), 'source_snapshot': '.tmp/iris-benchmark/phase03-source.zip',
        'snapshot_sha256': sha(ROOT / '.tmp/iris-benchmark/phase03-source.zip'),
        'source_hashes': {str(p.relative_to(ROOT)): sha(p) for p in sources}})
    print(json.dumps({'counts': {b: len(v) for b, v in plans.items()},
                      'cohorts': {b: dict(Counter(v.values())) for b, v in cohorts.items()}}))


if __name__ == '__main__':
    main()
