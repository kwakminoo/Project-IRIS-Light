"""Derive coverage from durable items; absent scores remain null. No model calls."""
import csv
import json
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path

from prepare import ROOT, OUT, read, sha
from iris.benchmark.core import atomic_json
from iris.benchmark.datasets import summarize

RUN_ID = 'wave19-hotfix03-essential-01'
RUN = ROOT / '.tmp/iris-benchmark/runs' / RUN_ID


def main():
    manifest = read(RUN / 'manifest.json')
    selection = read(OUT / 'selection.json')
    profile = read(OUT / 'baseline-profile.json')
    actual = [read(p) for p in (RUN / 'items').glob('*.json')]
    by_key = {(r['benchmark'], r['track'], r['task_id']): r for r in actual}
    assert len(by_key) == len(actual)
    rows = []
    for b, ids in selection['benchmarks'].items():
        dataset = {r['id']: r for r in read(ROOT / '.tmp/iris-benchmark/datasets' / (b + '.json'))}
        for task_id in ids:
            for track in ('B', 'C'):
                row = dict(by_key.get((b, track, task_id), {}))
                if not row:
                    row = {'run_id': RUN_ID, 'benchmark': b, 'track': track, 'task_id': task_id,
                        'category': dataset[task_id]['category'], 'status': 'NOT_RUN', 'score': None,
                        'success': None, 'failure_type': None, 'pending_reason': 'ENVIRONMENT_COMMIT_RESERVE',
                        'model': profile['model'], 'model_digest': profile['model_digest'],
                        'input_tokens': None, 'generated_tokens': None, 'cached_tokens': None,
                        'finish_reasons': None, 'model_calls': None, 'tool_calls': None,
                        'elapsed_seconds': None, 'peak_vram_mib': None}
                row.update(cohort=selection['cohorts'][b][task_id], training_eligible=False,
                    actual_context=profile['allocated_context'] if row.get('model_calls') else None,
                    actual_kv_cache=profile['kv_cache'] if row.get('model_calls') else None)
                rows.append(row)
    assert len(rows) == 120 and len({(r['benchmark'], r['task_id']) for r in rows}) == 60
    with (OUT / 'benchmark-results.jsonl').open('w', encoding='utf-8') as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False) + '\n')
    aggregates = {(r['benchmark'], r['track']): r for r in summarize(actual)}
    summary = []
    comparisons = []
    for b, ids in selection['benchmarks'].items():
        for track in ('B', 'C'):
            items = [r for r in rows if r['benchmark'] == b and r['track'] == track]
            attempted = [r for r in items if r['status'] != 'NOT_RUN']
            scored = [r for r in attempted if r.get('score') is not None]
            verified = sum(bool(r.get('success')) for r in scored)
            summary.append({**aggregates.get((b, track), {}), 'benchmark': b, 'track': track,
                'planned': len(items), 'attempted': len(attempted), 'valid_scored': len(scored),
                'verified_success': verified, 'failed': sum(r['status'] == 'FAIL' for r in attempted),
                'blocked': sum(r['status'] == 'BLOCKED' for r in attempted), 'not_run': len(items)-len(attempted),
                'scoring_completion_rate': len(scored)/len(items), 'verified_success_per_plan': verified/len(items),
                'official_scores': aggregates.get((b, track), {}).get('scores') or None,
                'cohorts': {cohort: {'planned': sum(r['cohort'] == cohort for r in items),
                    'scored': sum(r['cohort'] == cohort for r in scored)} for cohort in ('linked', 'independent')}})
        pairs = [i for i in ids if all(by_key.get((b, t, i), {}).get('score') is not None for t in ('B', 'C'))]
        common = [by_key[(b, t, i)] for i in pairs for t in ('B', 'C')]
        common_scores = {r['track']: r['scores'] for r in summarize(common)}
        comparisons.append({'benchmark': b, 'common_scored_tasks': len(pairs), 'scores': common_scores or None,
            'delta_C_minus_B': {k: common_scores['C'][k]-common_scores['B'][k] for k in common_scores.get('B', {})
                if k in common_scores.get('C', {})} or None})
    latest = read(sorted(OUT.glob('preflight-*.json'))[-1])
    totals = {key: sum(r[key] for r in summary) for key in
              ('planned', 'attempted', 'valid_scored', 'verified_success', 'failed', 'blocked', 'not_run')}
    status = 'GPU_VALIDATION_PENDING' if totals['not_run'] else 'WAVE2_CONDITIONAL_READY'
    atomic_json(OUT / 'benchmark-summary.json', {'run_id': RUN_ID, 'status': status, 'formal': False,
        'totals': totals, 'benchmarks': summary, 'common_scored_comparisons': comparisons,
        'limitations': ['Development subset only', 'Seed backend determinism unverified',
                        'Synthetic smoke excluded from official scores', 'Do not pool old code/profile runs']})
    fields = ['benchmark', 'track', 'planned', 'attempted', 'valid_scored', 'verified_success', 'failed',
              'blocked', 'not_run', 'scoring_completion_rate', 'verified_success_per_plan', 'official_scores']
    with (OUT / 'benchmark-summary.csv').open('w', encoding='utf-8-sig', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=fields)
        writer.writeheader()
        writer.writerows({k: json.dumps(row[k]) if k == 'official_scores' else row[k] for k in fields} for row in summary)
    atomic_json(OUT / 'evaluation-manifest.json', {'run_id': RUN_ID, 'status': 'FROZEN_BASELINE_INCOMPLETE',
        'canonical_manifest': str((RUN / 'manifest.json').relative_to(ROOT)),
        'canonical_manifest_sha256': sha(RUN / 'manifest.json'), 'selection': 'selection.json',
        'selection_sha256': sha(OUT / 'selection.json'), 'profile': 'baseline-profile.json',
        'profile_sha256': sha(OUT / 'baseline-profile.json'), 'source_identity': 'source-identity.json',
        'execution_order': ['ifeval', 'bfcl', 'tau2', 'swebench'], 'overall_budget_seconds': 14400,
        'budget_basis': 'Historical 200 items consumed 8655.68 measured item seconds; 4h cumulative ceiling allows slower 128K tools and grading, not a runtime guarantee.',
        'warm_start_commit_bytes': 10 * 1024**3, 'per_call_commit_bytes': 8 * 1024**3,
        'context_policy': 'Existing benchmark compression off; original history retained, input reservation enforced, long native results archived for Track C.',
        'result_policy': 'Raw provider text/tool calls and full execution outputs retained; private reasoning excluded; same ResultArtifacts SQLite/GZIP policy as product.',
        'isolation': 'Per track-task workspace and worker HOME; personal Memory/Wiki/context files disabled; no cross-task Artifact scope.',
        'intentional_track_difference': 'C uses installed IRIS Core system/tool policies, progressive schemas, native dispatch and scoped Artifact projection. Personal SOUL/Wiki deliberately omitted.',
        'auxiliary_roles': {'simulator': profile['model'], 'judge': profile['model'], 'digest': profile['model_digest'],
            'context': 131072, 'kv_cache': 'q8_0', 'reasoning_effort': 'high', 'temperature': 1.0,
            'top_p': 1.0, 'seed': 123, 'max_generation_tokens': 16384,
            'limits_per_role': manifest['profiles']['tau2'], 'must_remain_fixed_for_MK1': True},
        'remaining_gpu_gate': latest['reasons'], 'training_eligible': False})
    old = [read(p) for p in (ROOT / '.tmp/iris-benchmark/runs').glob('wave19-initial-*/items/*.json')]
    audit = read(ROOT / 'docs/code-review/wave19/recovery-05/all-runs-audit.json')
    assert len(old) == 200 and len({(r['benchmark'], r['track'], r['task_id']) for r in old}) == 200
    excluded = {(r['run_id'], r['benchmark'], r['track'], r['task_id']) for r in audit['adapter_caveat_records']}
    valid_old = [r for r in old if r.get('score') is not None and r['category'] != 'format_sensitivity'
        and (r['run_id'], r['benchmark'], r['track'], r['task_id']) not in excluded]
    historical = {'planned': 200, 'attempted': 200, 'scoring_eligible': 194,
        'valid_scored_excluding_17_caveats': len(valid_old), 'caveats_preserved': len(excluded),
        'verified_success': sum(bool(r.get('success')) for r in valid_old),
        'raw_statuses': dict(Counter(r['status'] for r in old)), 'failure_types': audit['failure_types'],
        'token_and_time_observations': {k: {'sum': sum(r.get(k) or 0 for r in old),
            'known_records': sum(r.get(k) is not None for r in old)} for k in
            ('input_tokens', 'generated_tokens', 'elapsed_seconds', 'model_calls', 'tool_calls')},
        'score_means_pooled': False}
    atomic_json(OUT / 'historical-comparison.json', historical)
    old_hashes = read(OUT / 'historical-hashes.json')
    changed = [name for name, expected in old_hashes.items() if not (ROOT / name).is_file() or sha(ROOT / name) != expected]
    references = {}
    for report in (ROOT / 'docs/code-review/wave19').rglob('benchmark-results.jsonl'):
        for line in report.read_text(encoding='utf-8').splitlines():
            row = json.loads(line)
            if row.get('raw_file') and row.get('raw_sha256'):
                references[row['raw_file']] = row['raw_sha256']
    continuation = read(ROOT / 'docs/code-review/wave19/recovery-05/continuation-plan.json')
    references.update({name: expected for name, expected in continuation['old_files'].items()
                       if '/items/' in name.replace('\\', '/')})
    raw_changed = [name for name, expected in references.items() if not (ROOT / name).is_file() or sha(ROOT / name) != expected]
    atomic_json(OUT / 'historical-integrity.json', {'files_checked': len(old_hashes), 'changed': changed,
        'raw_records_checked_against_prior_reports': len(references), 'raw_changed': raw_changed, 'passed': not changed and not raw_changed})
    assert not changed
    assert not raw_changed
    assert totals['attempted'] == len(actual) and all(r['score'] is None for r in rows if r['status'] == 'NOT_RUN')
    print(json.dumps({'status': status, 'totals': totals, 'historical_files_unchanged': len(old_hashes)}))


if __name__ == '__main__':
    main()
