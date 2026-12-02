"""Reuse Phase 03 environment checks and runner; preserve its selection and old run."""
import argparse
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import shutil
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
PREVIOUS = OUT.parent / 'phase-03'
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PREVIOUS))
from prepare import environment, read, sha
import importlib.util
spec = importlib.util.spec_from_file_location('phase03_resume', PREVIOUS / 'resume.py')
previous_resume = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous_resume)
from iris.benchmark.runner import code_version
from iris.benchmark.core import atomic_json

RUN_ID = 'wave19-hotfix04-final-essential-01'


def command():
    return [sys.executable, '-m', 'iris.benchmark.runner', '--run-id', RUN_ID, '--stage', 'essential',
            '--profile', str(OUT / 'baseline-profile.json'), '--plan', str(OUT / 'selection.json'),
            '--allow-pilot', '--time-budget', '14400']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--freeze', action='store_true')
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    if args.freeze:
        if (OUT / 'baseline-profile.json').exists():
            raise SystemExit('Already frozen; preserve this run and use a new ID for changed code.')
        profile = read(PREVIOUS / 'baseline-profile.json')
        profile['iris_code_version'] = code_version()
        atomic_json(OUT / 'baseline-profile.json', profile)
        shutil.copyfile(PREVIOUS / 'selection.json', OUT / 'selection.json')
        subprocess.run(command() + ['--prepare-only'], cwd=ROOT, check=True)
        canonical = ROOT / '.tmp/iris-benchmark/runs' / RUN_ID / 'manifest.json'
        shutil.copyfile(canonical, OUT / 'evaluation-manifest.json')
        atomic_json(OUT / 'baseline-freeze.json', {
            'run_id': RUN_ID, 'previous_run_id': previous_resume.RUN_ID,
            'previous_code_version': read(PREVIOUS / 'baseline-profile.json')['iris_code_version'],
            'code_version': profile['iris_code_version'],
            'selection_unchanged': sha(OUT / 'selection.json') == sha(PREVIOUS / 'selection.json'),
            'selection_sha256': sha(OUT / 'selection.json'), 'manifest_sha256': sha(canonical),
            'profile_sha256': sha(OUT / 'baseline-profile.json'),
            'canonical_manifest': str(canonical.relative_to(ROOT)),
        })
        return 0
    profile = read(OUT / 'baseline-profile.json')
    try:
        state = environment()
        reasons = previous_resume.reasons_for(state, profile)
    except Exception as exc:
        state = {'observation_error': str(exc)}
        reasons = ['Cannot establish runtime/resource safety: ' + str(exc)]
    if code_version() != profile['iris_code_version']:
        reasons.append('Source changed since freeze; a new run is required.')
    frozen = read(OUT / 'baseline-freeze.json')
    if sha(OUT / 'selection.json') != frozen['selection_sha256'] or sha(OUT / 'baseline-profile.json') != frozen['profile_sha256']:
        reasons.append('Frozen profile or selection changed.')
    if sha(ROOT / '.tmp/iris-benchmark/ollama-recovery-bin/ollama.exe') != profile['provider_binary_sha256']:
        reasons.append('Provider binary hash changed.')
    acceptance = read(OUT / 'product-acceptance.json')
    if not acceptance.get('baseline_allowed', False):
        reasons.append('Required product GPU scenarios/system validation remain pending.')
    result = {'status': 'PENDING' if reasons else 'READY', 'run_id': RUN_ID,
              'reasons': reasons, 'environment': state, 'gpu_inference_started': False}
    stamp = datetime.now(timezone(timedelta(hours=9))).strftime('%Y%m%d-%H%M%S')
    atomic_json(OUT / ('preflight-' + stamp + '.json'), result)
    print(json.dumps({k: result[k] for k in ('status', 'run_id', 'reasons')}, ensure_ascii=False), flush=True)
    if reasons or not args.execute:
        return 2 if reasons else 0
    return subprocess.run(command() + ['--resume'], cwd=ROOT).returncode


if __name__ == '__main__':
    raise SystemExit(main())
