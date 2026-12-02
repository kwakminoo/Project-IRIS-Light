"""Read-only preflight, then resume the frozen run. Never stops user processes or trains."""
import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone, timedelta

from prepare import ROOT, OUT, environment, read, sha
from iris.benchmark.core import atomic_json
from iris.benchmark.runner import code_version

RUN_ID = 'wave19-hotfix03-essential-01'


def reasons_for(state, profile):
    reasons = []
    if state['resources'].get('commit_free', 0) < 10 * 1024**3:
        reasons.append('Need 10 GiB warm-start Commit headroom; calls stop below 8 GiB. Smoke exhausted the reserve.')
    if any(p['name'].lower().startswith('python') for p in state['processes']):
        reasons.append('Windows training process candidate; no GPU benchmark allowed.')
    for distro, value in state['wsl'].items():
        if value['returncode'] or any(any(term in line.lower() for term in
                ('qlora', 'accelerate', 'unsloth', 'train.py', 'train_', 'iris-model', 'iris_model'))
                for line in value['candidates']):
            reasons.append(distro + ': training absence cannot be established.')
    for port in ('11434', '11436'):
        if state['servers'][port]['ps']['models']:
            reasons.append('Another Ollama server has loaded models: ' + port)
    models = state['servers']['11437']['ps']['models']
    if len(models) != 1 or any(m['digest'] != profile['model_digest'] or m['context_length'] != 131072 for m in models):
        reasons.append('Dedicated model is unloaded or identity/context differs. Use the guarded Phase 01 launcher when idle.')
    if state['servers']['11437']['version']['version'] != profile['ollama_version']:
        reasons.append('Provider version changed; new validation/run ID required.')
    runners = [p for p in state['processes'] if p['name'].lower() == 'llama-server.exe']
    if len(runners) != 1 or not all(flag in runners[0]['command'] for flag in
            ('-c 131072', '-np 1', '--cache-type-k q8_0', '--cache-type-v q8_0', '--flash-attn on')):
        reasons.append('Current runner Q8/128K/Parallel/Flash Attention evidence differs.')
    if not any(all(p.get('environment', {}).get(k) == v for k, v in {
            'OLLAMA_CONTEXT_LENGTH': '131072', 'OLLAMA_KV_CACHE_TYPE': 'q8_0', 'OLLAMA_NUM_PARALLEL': '1',
            'OLLAMA_MAX_LOADED_MODELS': '1', 'OLLAMA_NO_CLOUD': '1', 'CUDA_MODULE_LOADING': 'EAGER'}.items())
            for p in state['processes'] if p['name'].lower() == 'ollama.exe'):
        reasons.append('Live server environment does not match the frozen profile.')
    return reasons


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    profile = read(OUT / 'baseline-profile.json')
    state = environment()
    reasons = reasons_for(state, profile)
    if code_version() != profile['iris_code_version']:
        reasons.append('IRIS code hash changed; preserve results and use a new run ID.')
    if sha(ROOT / '.tmp/iris-benchmark/ollama-recovery-bin/ollama.exe') != profile['provider_binary_sha256']:
        reasons.append('Provider binary hash changed.')
    stamp = datetime.now(timezone(timedelta(hours=9))).strftime('%Y%m%d-%H%M%S')
    result = {'status': 'BLOCKED' if reasons else 'READY', 'reasons': reasons, 'environment': state,
              'gpu_inference_started': False, 'run_id': RUN_ID, 'training_eligible': False}
    atomic_json(OUT / ('preflight-' + stamp + '.json'), result)
    print(json.dumps({k: result[k] for k in ('status', 'reasons', 'run_id')}), flush=True)
    if reasons or not args.execute:
        return 2 if reasons else 0
    command = [sys.executable, '-m', 'iris.benchmark.runner', '--run-id', RUN_ID, '--stage', 'essential',
        '--profile', str(OUT / 'baseline-profile.json'), '--plan', str(OUT / 'selection.json'),
        '--allow-pilot', '--time-budget', '14400', '--resume']
    return subprocess.run(command, cwd=ROOT).returncode


if __name__ == '__main__':
    raise SystemExit(main())
