"""Offline consistency check for the handoff; no inference and no file mutation."""
from prepare import ROOT, OUT, read, sha
from iris.benchmark.runner import code_version

required = ('final-validation.md baseline-profile.json evaluation-manifest.json benchmark-results.jsonl '
            'benchmark-summary.csv benchmark-summary.json benchmark-analysis.md failure-attribution.md '
            'pre-training-evaluation-contract.md reproduction-resume.md final-handoff.md').split()
assert all((OUT / name).is_file() for name in required), [name for name in required if not (OUT / name).is_file()]
manifest = read(OUT / 'evaluation-manifest.json')
canonical = ROOT / manifest['canonical_manifest']
assert sha(canonical) == manifest['canonical_manifest_sha256']
assert sha(OUT / 'baseline-profile.json') == manifest['profile_sha256']
assert sha(OUT / 'selection.json') == manifest['selection_sha256']
profile = read(OUT / 'baseline-profile.json')
assert code_version() == profile['iris_code_version'] == read(canonical)['code_version']
selection = read(OUT / 'selection.json')
import json
rows = [json.loads(line) for line in (OUT / 'benchmark-results.jsonl').read_text(encoding='utf-8').splitlines()]
expected = {(b, t, i) for b, ids in selection['benchmarks'].items() for i in ids for t in ('B', 'C')}
assert len(rows) == len(expected) == 120
assert {(r['benchmark'], r['track'], r['task_id']) for r in rows} == expected
assert sum(len(ids) for ids in selection['benchmarks'].values()) == 60
assert all(r['score'] is None and r['actual_context'] is None and r['actual_kv_cache'] is None
           for r in rows if r['status'] == 'NOT_RUN')
summary = read(OUT / 'benchmark-summary.json')
assert summary['totals']['attempted'] + summary['totals']['not_run'] == 120
assert summary['totals']['valid_scored'] == sum(r['score'] is not None for r in rows)
assert read(OUT / 'historical-integrity.json')['passed']
assert all(row['unchanged'] for row in read(OUT / 'phase02-hash-reuse.json').values())
for row in read(OUT / 'benchmark-summary.json')['benchmarks']:
    if row['valid_scored'] == 0:
        assert row['official_scores'] is None
print('PASS: 11 deliverables, 60 IDs/120 pairs, immutable manifest/source, null unscored results, historical integrity.')
