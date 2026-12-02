"""Rebuild metadata-only reports; original model output stays in the run directory."""
import csv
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
    assert sys.argv[1] in ('recovery-02', 'recovery-03', 'recovery-04', 'recovery-05')
    DOC = DOC.parent / sys.argv[1]
PLAN = json.loads((DOC / 'continuation-plan.json').read_text(encoding='utf-8'))
RUN = ROOT / '.tmp/iris-benchmark/runs' / PLAN['new_run']


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def save(name, value):
    (DOC / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    plan = PLAN
    manifest = read(RUN / 'manifest.json')
    old_manifest = read(ROOT / '.tmp/iris-benchmark/runs/wave19-initial-01/manifest.json')
    assert manifest['plans'] == old_manifest['plans'], 'Frozen selection changed'
    for path, expected in plan['old_files'].items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected
    key = lambda r: (r['benchmark'], r['track'], r['task_id'])
    old = {key(r) for r in plan['skip_completed']}
    planned = {(b, t, i) for b, p in manifest['plans'].items() for i in p['initial'] for t in ('B', 'C')}
    expected = planned - old
    assert len(planned) == 200 and len(expected) == plan['expected_new_attempts']
    files = {p: read(p) for p in sorted((RUN / 'items').glob('*.json'))}
    rows = list(files.values())
    raw_files = {key(r): p for p, r in files.items()}
    keys = {key(r) for r in rows}
    assert len(keys) == len(rows) and keys <= expected and not (keys & old)
    for r in rows:
        assert r['code_version'] == manifest['code_version']
        assert r['profile'] == manifest['profiles'][r['benchmark']]
        assert r['stage'] == 'initial' and r['attempt'] == 1 and not r['retried']
    fields = ('benchmark', 'track', 'task_id', 'category', 'run_id', 'stage', 'score', 'success',
              'status', 'failure_type', 'attempt', 'retried', 'model_calls', 'tool_calls',
              'tool_success', 'tool_failure', 'tool_result_unverified', 'elapsed_seconds',
              'input_tokens', 'generated_tokens', 'total_model_calls', 'total_input_tokens',
              'total_generated_tokens', 'inference_seconds', 'finish_reasons', 'context_overflow',
              'resources', 'gpu_observation', 'source_revision', 'code_version')
    compact = []
    for r in rows:
        item = {k: r.get(k) for k in fields}
        item['error'] = (r.get('error') or '')[:2000] or None
        if (plan['new_run'] in ('wave19-initial-03', 'wave19-initial-04') and r['benchmark'] == 'bfcl'
                and r['track'] == 'C' and r.get('category') != 'format_sensitivity'
                and not r.get('category', '').startswith(('memory', 'multi_turn'))):
            item['measurement_caveat'] = 'native_single_turn_batch_capture_unverified; original checker output retained'
            item['audit_status'] = 'BLOCKED'
            item['score_validity'] = 'UNVERIFIED_ADAPTER_BOUNDARY'
        item['context_stage'] = None
        if r.get('failure_type') == 'CONTEXT':
            error = (r.get('error') or '').lower()
            item['context_stage'] = ('preflight_input_reservation' if 'before provider call' in error else
                                     'observed_usage_reservation' if 'verified input reservation' in error else 'other_context_limit')
        raw = raw_files[key(r)]
        item['raw_file'] = str(raw.relative_to(ROOT))
        item['raw_sha256'] = hashlib.sha256(raw.read_bytes()).hexdigest()
        tool_keys = Counter(json.dumps([t.get('name'), t.get('arguments')], sort_keys=True, ensure_ascii=False)
                            for t in r.get('tools', []))
        observation_keys = Counter(json.dumps([t.get('name'), t.get('arguments'), t['result']], sort_keys=True, ensure_ascii=False)
                                   for t in r.get('tools', []) if 'result' in t)
        item['external_tool_records'] = len(r.get('tools', []))
        item['duplicate_external_calls'] = sum(n - 1 for n in tool_keys.values())
        item['identical_tool_observation_repeats'] = sum(n - 1 for n in observation_keys.values())
        interrupted = plan.get('interrupted_attempt')
        if interrupted and key(interrupted) == key(r):
            item['prior_incomplete_attempt'] = interrupted
        if r['benchmark'] == 'swebench':
            work_id = hashlib.sha256(''.join(key(r)).encode()).hexdigest()
            patch = RUN / 'work' / work_id / 'attempt-1/model.patch'
            item['patch_bytes'] = patch.stat().st_size if patch.exists() else None
            item['official'] = r.get('official')
        compact.append(item)
    save('benchmark-results.json', compact)
    (DOC / 'benchmark-results.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in compact), encoding='utf-8')
    summary = read(RUN / 'summary.json')
    assert sum(r['attempted'] for r in summary) == len(rows), 'Run is writing a checkpoint; retry reporting after it finishes'
    save('benchmark-summary.json', summary)
    with (DOC / 'benchmark-summary.csv').open('w', encoding='utf-8-sig', newline='') as out:
        columns = list(dict.fromkeys(k for r in summary for k in r))
        writer = csv.DictWriter(out, fieldnames=columns)
        writer.writeheader()
        writer.writerows({k: json.dumps(v, ensure_ascii=False) if isinstance(v, dict) else v for k, v in r.items()} for r in summary)
    indexed = {key(r): r for r in rows}
    old_runs = {key(r): r.get('run_id', plan.get('previous_run')) for r in plan['skip_completed']}
    coverage = [{'benchmark': b, 'track': t, 'task_id': i,
                 'run_id': old_runs[b, t, i] if (b, t, i) in old else (plan['new_run'] if (b, t, i) in keys else None),
                 'status': next(r['status'] for r in plan['skip_completed'] if key(r) == (b, t, i)) if (b, t, i) in old else indexed.get((b, t, i), {}).get('status', 'NOT_RUN')}
                for b, t, i in sorted(planned)]
    save('benchmark-coverage.json', coverage)
    paired = {}
    for benchmark in manifest['plans']:
        pairs = [(indexed[benchmark, 'B', i], indexed[benchmark, 'C', i])
                 for i in manifest['plans'][benchmark]['initial']
                 if (benchmark, 'B', i) in keys and (benchmark, 'C', i) in keys
                 and indexed[benchmark, 'B', i].get('category') != 'format_sensitivity'
                 and indexed[benchmark, 'B', i].get('score') is not None
                 and indexed[benchmark, 'C', i].get('score') is not None]
        metrics = {}
        for metric in ('prompt_strict', 'prompt_loose', 'accuracy', 'reward', 'resolved'):
            valid = [(b['score'][metric], c['score'][metric]) for b, c in pairs if metric in b['score'] and metric in c['score']]
            if valid:
                b = sum(v[0] for v in valid) / len(valid)
                c = sum(v[1] for v in valid) / len(valid)
                metrics[metric] = {'n': len(valid), 'B': b, 'C': c, 'C_minus_B': c - b}
        paired[benchmark] = {'scored_pairs': len(pairs), 'task_ids': [b['task_id'] for b, c in pairs], 'metrics': metrics}
    audit = {'as_of_kst': datetime.now(ZoneInfo('Asia/Seoul')).isoformat(), 'new_records': len(rows),
             'new_expected': len(expected), 'old_records_unchanged': len(old), 'not_run': len(expected - keys),
             'coverage_records': len(coverage), 'pooled_scores_across_profiles': False,
             'formal_ready': False, 'failure_types': dict(Counter(r['failure_type'] for r in rows if r['failure_type'])),
             'statuses': dict(Counter(r['status'] for r in rows)),
             'context_stages': dict(Counter(r['context_stage'] for r in compact if r['context_stage'])),
             'paired': paired, 'code_version': manifest['code_version'],
             'raw_run': str(RUN), 'raw_results_sha256': hashlib.sha256((RUN / 'results.jsonl').read_bytes()).hexdigest(),
             'tool_repetition_observations': [{
                 'benchmark': b, 'track': t,
                 **{k: sum(r[k] for r in compact if r['benchmark'] == b and r['track'] == t)
                    for k in ('external_tool_records', 'duplicate_external_calls', 'identical_tool_observation_repeats')}
             } for b, t in sorted({(r['benchmark'], r['track']) for r in rows})],
             'minimum_commit_free_gib': min((r['resources']['commit_free'] / 2**30 for r in rows if r.get('resources', {}).get('commit_free') is not None), default=None)}
    save('audit.json', audit)
    by_track = {(r['benchmark'], r['track']): r for r in summary}
    references = {'ifeval': '동일 조건 OpenAI 공식값 미확인; HF 자체 재현69.5%는 별도 조건',
                  'bfcl': '동일 모델·High·revision 공개값 미확인',
                  'tau2': 'τ² v0.2.0; Tau-Bench 1 공개값과 다른 평가',
                  'swebench': 'OpenAI High60.7%, 내부 scaffold/477 subset'}
    totals = {'ifeval': 541, 'bfcl': 5106, 'tau2': 278, 'swebench': 500}
    primary = {'ifeval': 'prompt_strict', 'bfcl': 'accuracy', 'tau2': 'reward', 'swebench': 'resolved'}
    lines = ['# 복구 후 초기 평가 결과', '',
             f"집계 시점: {audit['as_of_kst']}. 새 실행 **{len(rows)}/{len(expected)}개 기록**, 미실행 **{len(expected)-len(rows)}개**. 이전{len(old)}개 기록의 SHA256은 그대로다. 총200개 표본의 실행 coverage만 연결하며, 이전 프로필과 점수는 합산하지 않는다.", '',
             '**파일럿 부분 표본이며 전체 공식 점수가 아니다.** 모델·공식 소스·코드는 실행 중 동결했다. Smoke는 제외하고 점수가 없는 결과를0으로 채우지 않았다.', '',
             '| Benchmark | Official Reference | Raw GPT-OSS 20B | IRIS GPT-OSS 20B | Difference | Coverage | Status |',
             '|---|---|---|---|---|---|---|']
    for b in totals:
        metric = primary[b]
        values = []
        for t in ('B', 'C'):
            group = by_track.get((b, t), {})
            score = group.get('scores', {}).get(metric)
            values.append('미채점' if score is None else f"{score:.1%} ({group['scored']}개 채점)")
        pair = paired[b]['metrics'].get(metric)
        difference = f"동일{pair['n']}개 {pair['C_minus_B']*100:+.1f}%p" if pair else '비교 가능한 동일 채점 문항 없음'
        coverage_text = ' / '.join(f"{t} 시도{by_track.get((b,t),{}).get('attempted',0)}, 채점{by_track.get((b,t),{}).get('scored',0)}/{totals[b]}" for t in ('B','C'))
        lines.append(f"| {b} ({metric}) | {references[b]} | {values[0]} | {values[1]} | {difference} | {coverage_text} | PARTIAL |")
    if plan['new_run'] in ('wave19-initial-03', 'wave19-initial-04'):
        lines[2:2] = ['> **후속 감사:** BFCL C 단일 응답에서 첫 native callback만 채점기에 전달될 수 있었음이 확인됐다. 아래 BFCL 혼합 평균·Difference는 원래 checker 출력의 이력이며 IRIS 성능 비교 근거로 사용하지 않는다. 모델 오답으로만 귀속할 수 없다. 원본 결과는 변경하지 않았으며 [recovery-05 수정 및 검증](../recovery-05/README.md)을 참고한다.', '']
    lines.extend(['', 'B/C 각 열은 해당 트랙의 유효 채점 집합이다. Difference는 **양쪽 모두 채점된 동일 문항만** 다시 골라 계산하므로, 결측이 있으면 두 열의 단순 차와 다를 수 있다. BFCL format_sensitivity는 별도 진단이며 공식 accuracy 집계에서 제외한다. BFCL 표본 평균을 leaderboard 종합점수로 환산하지 않는다.', '',
                  '공개 reference의 출처와 조건은 [기존 reference 기록](../official-reference.json), [기존 비교 보고서](../benchmark-analysis.md)에 있다. 공개값과 이 로컬 파일럿의 차이는 계산하지 않는다.', '',
                  '## 비용과 실행 한도', '',
                  '| Benchmark / Track | 평균 입력 토큰 | 평균 생성 토큰 | 평균 초 | 평균 모델 호출 | 평균 도구 호출 | 미채점 |',
                  '|---|---:|---:|---:|---:|---:|---:|'])
    number = lambda v: 'unknown' if v is None else f'{v:.2f}'
    for r in summary:
        lines.append('| ' + r['benchmark'] + ' / ' + r['track'] + ' | ' + ' | '.join(number(r.get(k)) for k in ('mean_input_tokens','mean_generated_tokens','mean_elapsed_seconds','mean_model_calls','mean_tool_calls')) + f" | {r['unscored']} |")
    lines.extend(['', '입력·생성 평균은 usage가 있는 기록만의 평균이다. 도구/모델 호출과 시간은 저장된 시도 기록을 기준으로 한다. τ²의 Agent·simulator·judge 총량은 summary의 total_* 필드로 별도 제공한다. Context나 환경 차단이 빠른 실패라 평균 시간을 낮출 수 있으므로 성공 작업 속도로 해석하지 않는다.', '',
                  '## 실패와 보존', '',
                  'CONTEXT의 세부 단계는 audit.json의 context_stages에 있다. 사전 입력 예약 초과와 응답 usage 기준 예약 초과를 구분한다. 이 분류를 Windows RAM 부족 또는 실제 서버 context overflow와 같은 뜻으로 사용하지 않는다.', '',
                  'audit.json의 tool_repetition_observations는 같은 작업 안에서 같은 도구·인자를 반복한 횟수와 반환값까지 같은 반복 횟수다. 확인·재시도가 필요할 수도 있으므로 이를 불필요한 호출 빈도라고 단정하지 않는다. 불필요 여부의 확정률은 UNVERIFIED다.', '',
                  '실패 유형: `' + json.dumps(audit['failure_types'], ensure_ascii=False) + '`.', '',
                  f"[전체200개 coverage](benchmark-coverage.json), [새 실행 JSONL](benchmark-results.jsonl), [요약 CSV](benchmark-summary.csv), [범주별·비용 상세 JSON](benchmark-summary.json), [동일 문항 비교와 무결성 감사](audit.json). 결과 파일은 메타데이터 사본이며 각 행의 raw_file/raw_sha256이 원본 결과를 가리킨다. 공식 checker 원문·모델 출력·도구 기록·Docker 로그는 `.tmp/iris-benchmark/runs/{plan['new_run']}`에 보존한다.", '',
                  '[실패 책임 및 MK1 방향](../recovery-02/failure-training-direction.md). 도구 실행 성공과 업무 완료를 구분하며, 불필요한 호출이나 허위 완료를 검증 없이 자동 판정하지 않는다. 공식 benchmark 자료를 학습 데이터에 편입하지 않는다.', ''])
    (DOC / 'benchmark-analysis.md').write_text('\n'.join(lines), encoding='utf-8')
    print(json.dumps({k: audit[k] for k in ('as_of_kst', 'new_records', 'not_run', 'failure_types', 'paired')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
