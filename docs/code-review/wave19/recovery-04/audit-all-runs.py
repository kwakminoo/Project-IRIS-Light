"""Audit coverage across frozen cohorts; never combine their scores."""
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[4]
DOC = Path(__file__).resolve().parent
if len(sys.argv) > 1:
    assert sys.argv[1] in ('recovery-04', 'recovery-05')
    DOC = DOC.parent / sys.argv[1]
BASE = ROOT / '.tmp/iris-benchmark/runs'
read = lambda p: json.loads(p.read_text(encoding='utf-8'))
key = lambda r: (r['benchmark'], r['track'], r['task_id'])
plan = read(DOC / 'continuation-plan.json')
for path, expected in plan['old_files'].items():
    assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected
original = read(BASE / 'wave19-initial-01/manifest.json')
planned = {(b, t, i) for b, p in original['plans'].items() for i in p['initial'] for t in ('B', 'C')}
assert len(planned) == 200
all_rows, cohorts, hashes = [], {}, {}
for name in [*plan['previous_runs'], plan['new_run']]:
    run = BASE / name
    manifest = read(run / 'manifest.json')
    assert manifest['plans'] == original['plans']
    rows = []
    for path in sorted((run / 'items').glob('*.json')):
        row = read(path)
        assert row['code_version'] == manifest['code_version']
        assert row['profile'] == manifest['profiles'][row['benchmark']]
        assert row['attempt'] == 1 and not row['retried'] and row['stage'] == 'initial'
        hashes[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
        rows.append(row)
    all_rows.extend(rows)
    cohorts[name] = {'records': len(rows), 'code_version': manifest['code_version'],
                     'statuses': dict(Counter(r['status'] for r in rows)),
                     'failure_types': dict(Counter(r['failure_type'] for r in rows if r['failure_type'])),
                     'by_benchmark': {}}
    indexed = {key(r): r for r in rows}
    for benchmark, selection in manifest['plans'].items():
        tracks = {}
        for track in ('B', 'C'):
            group = [r for r in rows if r['benchmark'] == benchmark and r['track'] == track]
            eligible = [r for r in group if r.get('category') != 'format_sensitivity']
            scored = [r for r in eligible if r.get('score') is not None]
            metrics = sorted({k for r in scored for k in r['score'] if not k.startswith('instruction_')})
            tracks[track] = {'recorded': len(group), 'scored': len(scored),
                             'diagnostic_records': len(group) - len(eligible),
                             'unscored': len(eligible) - len(scored),
                             'scores': {m: sum(r['score'][m] for r in scored) / len(scored) for m in metrics}}
        pairs = [(indexed[benchmark, 'B', i], indexed[benchmark, 'C', i]) for i in selection['initial']
                 if all((benchmark, t, i) in indexed and indexed[benchmark, t, i].get('score') is not None
                        and indexed[benchmark, t, i].get('category') != 'format_sensitivity' for t in ('B', 'C'))]
        metrics = sorted({k for b, c in pairs for k in b['score'] if not k.startswith('instruction_')})
        paired = {m: {'n': len(pairs), 'B': sum(b['score'][m] for b, c in pairs) / len(pairs),
                      'C': sum(c['score'][m] for b, c in pairs) / len(pairs),
                      'C_minus_B': sum(c['score'][m] - b['score'][m] for b, c in pairs) / len(pairs)} for m in metrics}
        cohorts[name]['by_benchmark'][benchmark] = {'tracks': tracks, 'paired': paired,
            'single_turn_C_adapter_audit_limited': benchmark == 'bfcl' and name in ('wave19-initial-03', 'wave19-initial-04')}
keys = {key(r) for r in all_rows}
assert len(keys) == len(all_rows) and keys <= planned
limited = [r for r in all_rows if r['run_id'] in ('wave19-initial-03', 'wave19-initial-04')
           and r['benchmark'] == 'bfcl' and r['track'] == 'C' and r.get('score') is not None
           and r.get('category') != 'format_sensitivity' and not r.get('category', '').startswith(('memory', 'multi_turn'))]
audit = {'as_of_kst': datetime.now(ZoneInfo('Asia/Seoul')).isoformat(),
         'planned': len(planned), 'recorded': len(all_rows), 'not_run': len(planned - keys),
         'unique_pairs': True, 'old_records_hashes_verified': len(plan['skip_completed']),
         'pooled_scores': False, 'formal_ready': False,
         'statuses': dict(Counter(r['status'] for r in all_rows)),
         'failure_types': dict(Counter(r['failure_type'] for r in all_rows if r['failure_type'])),
         'scored_records_excluding_diagnostics': sum(r.get('score') is not None and r.get('category') != 'format_sensitivity' for r in all_rows),
         'diagnostic_records': sum(r.get('category') == 'format_sensitivity' for r in all_rows),
         'checker_scored_records_with_adapter_caveat': len(limited),
         'adapter_caveat_records': [{k: r[k] for k in ('run_id', 'benchmark', 'track', 'task_id', 'category', 'score')} for r in limited],
         'cohorts': cohorts, 'item_hashes': hashes}
(DOC / 'all-runs-audit.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
primary = {'ifeval': 'prompt_strict', 'bfcl': 'accuracy', 'tau2': 'reward', 'swebench': 'resolved'}
totals = {'ifeval': 541, 'bfcl': 5106, 'tau2': 278, 'swebench': 500}
references = {'ifeval': '동일 조건 OpenAI 공식값 미확인', 'bfcl': '동일 모델·High·revision 공개값 미확인',
              'tau2': 'τ² v0.2.0; Tau-Bench 1과 다름', 'swebench': 'OpenAI High60.7%, 내부477 subset/scaffold'}
lines = ['# 실행별 비교 — 점수 합산 없음', '',
         f"{audit['as_of_kst']}: 총200개 중 {len(all_rows)}개 기록, {audit['not_run']}개 NOT_RUN. 이전{len(plan['skip_completed'])}개 원본hash 일치. 이 표의 각 행은 독립된 코드/프로필 집합이다.", '',
         '| Benchmark / Run | Official Reference | Raw GPT-OSS 20B | IRIS GPT-OSS 20B | Difference | Coverage | Status |',
         '|---|---|---|---|---|---|---|']
for name, cohort in cohorts.items():
    for benchmark, group in cohort['by_benchmark'].items():
        tracks, metric = group['tracks'], primary[benchmark]
        if not any(t['recorded'] for t in tracks.values()):
            continue
        values = ['미채점' if metric not in tracks[t]['scores'] else
                  f"{tracks[t]['scores'][metric]:.1%} ({tracks[t]['scored']}개)" for t in ('B', 'C')]
        pair = group['paired'].get(metric)
        difference = f"동일{pair['n']}개: {pair['C_minus_B']*100:+.1f}%p" if pair else '비교 가능한 동일 채점 문항 없음'
        if group['single_turn_C_adapter_audit_limited']:
            difference = 'C 단일응답 호출 누락 결함: 혼합 평균의 성능 비교 보류'
        coverage = ' / '.join(f"{t}기록{tracks[t]['recorded']}, 채점{tracks[t]['scored']}/{totals[benchmark]}" for t in ('B', 'C'))
        lines.append(f"| {benchmark} {name.removeprefix('wave19-')} | {references[benchmark]} | {values[0]} | {values[1]} | {difference} | {coverage} | PARTIAL |")
lines.extend(['', '각 B/C 열은 그 트랙에서 공식 checker가 점수를 반환한 집합의 평균이다. 어댑터 감사 제한이 표시된 과거 점수의 유효성은 미확인이다. Difference는 동일 run 안에서 양쪽 모두 채점된 문항만의 차이다. 결측 때문에 두 열의 단순 차와 다를 수 있다. 서로 다른 run 사이의 점수 차이는 IRIS 개선 효과로 해석하지 않는다.', '',
              'BFCL의 format_sensitivity6개 track-task는 비채점 진단이며 공식 accuracy에서 제외한다. 기록 수에는 포함한다. 이 표본 평균은 범주 가중 leaderboard 종합점수가 아니다. CONTEXT/BUDGET_EXCEEDED/ENVIRONMENT/SYSTEM/PROVIDER의 score=null은0점으로 변환하지 않았다.', '',
              'initial03/04 BFCL C의 단일응답 경로는 첫 native callback만 채점기에 넘길 수 있었음이 후속 감사에서 확인됐다. 원래 점수·분류는 보존하지만 이 경로가 섞인 평균으로 IRIS 성능을 주장하지 않는다. 수정 전후 실제 합성 회귀 증거는 [recovery-05](../recovery-05/README.md)에 있다. 과거 문항은 재응답·재채점하지 않았다.', '',
              '공개 reference 조건과 출처는 [공식 reference 기록](../official-reference.json)에 있다. HF IFEval 재현값69.5%는 OpenAI 공식값이 아니며 이 로컬 조건과 다르다. 공개값과의 수치 차이를 계산하지 않는다.', '',
              '범주별 성능·토큰·시간·호출 비용은 각 실행의 benchmark-summary.json/CSV와 분석에 있다: [initial02](../recovery-02/benchmark-analysis.md), [initial03](../recovery-03/benchmark-analysis.md), [initial04](../recovery-04/benchmark-analysis.md), [initial05](../recovery-05/benchmark-analysis.md). 동일한 요청도 seed 결정론이 입증되지 않았으므로 재현성 한계를 유지한다.', '',
              'SWE 작업 지시와 C의 context 선택 편향, 허위 완료 및 불필요한 호출의 미검증 범위는 [남은 범위 감사](../recovery-03/remaining-audit.md)와 [실패 책임 분석](failure-training-direction.md)에 기록했다.', ''])
(DOC / 'cohort-comparison.md').write_text('\n'.join(lines), encoding='utf-8')
print(json.dumps({k: v for k, v in audit.items() if k not in ('cohorts', 'item_hashes')}, ensure_ascii=False))
