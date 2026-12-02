"""Check the final handoff against files, frozen identities, and latest testcase evidence."""
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
sys.path.insert(0, str(ROOT))
from iris.benchmark.core import atomic_json
from iris.benchmark.runner import code_version
from record_evidence import sha


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def main():
    frozen = read(OUT / 'baseline-freeze.json')
    assert code_version() == frozen['code_version']
    assert sha(OUT / 'selection.json') == frozen['selection_sha256']
    assert sha(OUT / 'selection.json') == sha(OUT.parent / 'phase-03/selection.json')
    assert sha(OUT / 'baseline-profile.json') == frozen['profile_sha256']
    assert sha(OUT / 'evaluation-manifest.json') == frozen['manifest_sha256']
    canonical = ROOT / frozen['canonical_manifest']
    assert sha(canonical) == frozen['manifest_sha256']
    assert not list((canonical.parent / 'items').glob('*.json'))
    assert (canonical.parent / 'results.jsonl').stat().st_size == 0
    selection = read(OUT / 'selection.json')
    counts = {key: len(value) * 2 for key, value in selection['benchmarks'].items()}
    assert counts == {'ifeval': 20, 'bfcl': 60, 'tau2': 30, 'swebench': 10}
    preflight_path = sorted(OUT.glob('preflight-2*.json'))[-1]
    preflight = read(preflight_path)
    assert preflight['status'] == 'PENDING' and not preflight['gpu_inference_started']
    acceptance = read(OUT / 'product-acceptance.json')
    assert not acceptance['PRODUCT_READY'] and not acceptance['baseline_allowed']
    assert all(row['status'] == 'NOT_RUN' and row['attempts_this_phase'] == 0 for row in acceptance['scenarios'])
    atomic_json(OUT / 'baseline-status.json', {
        'status': 'PENDING', 'BASELINE_READY': False, 'GPU_VALIDATION_PENDING': True,
        'run_id': frozen['run_id'], 'previous_run_id': frozen['previous_run_id'],
        'source_code_version': frozen['code_version'], 'selection_unchanged': True,
        'unique_tasks': 60, 'track_tasks': 120, 'completed': 0, 'NOT_RUN': 120,
        'by_benchmark': {name: {'NOT_RUN': count, 'score': None} for name, count in counts.items()},
        'score': None, 'cumulative_execution_seconds': 0, 'time_budget_seconds': 14400,
        'commit_guard_gib': {'cold_load': 24, 'warm_start': 10, 'inference': 8},
        'preflight': preflight_path.name, 'preflight_reasons': preflight['reasons'],
        'launcher_failure': 'Need 24 GiB commit headroom for cold load',
        'observed_commit_free_gib': preflight['environment']['resources']['commit_free'] / 1024**3,
        'gpu_inference_started': False,
        'resume_command': '.venv/Scripts/python.exe -X utf8 docs/code-review/wave19-hotfix/phase-04-final/resume.py --execute'})
    latest = {}
    for path in OUT.rglob('*.xml'):
        if path.name == 'stage03-red.xml':  # Test-authoring collection error, preserved separately.
            continue
        root = ET.parse(path).getroot()
        for suite in root.iter('testsuite'):
            for case in suite.iter('testcase'):
                key = case.get('classname', '') + '::' + case.get('name', '')
                stamp = suite.get('timestamp', '')
                if key not in latest or stamp > latest[key]['timestamp']:
                    status = ('FAIL' if case.find('failure') is not None or case.find('error') is not None
                              else 'SKIP' if case.find('skipped') is not None else 'PASS')
                    latest[key] = {'timestamp': stamp, 'status': status, 'report': str(path.relative_to(OUT))}
    unresolved = {key: row for key, row in latest.items() if row['status'] == 'FAIL'}
    assert not unresolved, unresolved
    required = ['final-recovery-report.md', 'focused-validation-results.md', 'product-acceptance.json',
                'baseline-status.json', 'final-handoff.md']
    assert all((OUT / name).is_file() for name in required)
    assert not any(word in (OUT / 'ide-theia-final.log').read_text(encoding='utf-8', errors='replace')
                   for word in ('getPosition', 'root ERROR'))
    atomic_json(OUT / 'closing-audit.json', {'required_artifacts': required,
        'frozen_source_matches': True, 'selection_unchanged': True, 'latest_testcase_evidence': latest,
        'unresolved_test_failures': unresolved, 'PRODUCT_READY': False, 'BASELINE_READY': False,
        'wave2_status': 'BLOCKED', 'GPU_VALIDATION_PENDING': True})
    print('Audit PASS: frozen identities, 120 NOT_RUN, latest testcase evidence, required reports, honest readiness gates.')


if __name__ == '__main__':
    main()
