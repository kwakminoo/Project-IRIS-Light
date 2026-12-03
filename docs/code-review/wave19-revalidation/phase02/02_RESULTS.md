# Wave 1.9 Revalidation Phase 02 — 본측정 결과

2026-12-03~04 KST. Run `wave19-revalidation-phase02-original-01`. 실제 GPT-OSS 원본 100문제를 B(raw GPT-OSS)/C(IRIS GPT-OSS)에서 각각 새로 실행해 **200/200건을 기록**했다. 공식 유효 채점 **168건**, 비채점 진단 **6건**, 미채점 **26건**이다. 전체 계획의 실행 완료와 모든 문항의 유효 채점 완료는 다르다.

## 범위와 설정

IFEval30, BFCL50, τ²15, SWE Verified5의 원본 ID·시나리오를 유지했다. Phase01 점수는 재사용하지 않았다. GPT-OSS20B / High / 실제131072 context / 입력110592 / 생성16384 / 안전4096 / Q8 K/V / Flash Attention ON / parallel1 / 로컬 Ollama11437 설정을 그대로 사용했다. 설치 Core·소스·평가기·데이터·문제별 예산의 일치 검사를 통과했다.

## 공식 채점된 항목의 성능과 coverage

성공률의 분모는 공식 채점된 항목만이다. IFEval은 prompt strict, BFCL은 선택 항목 accuracy, τ²는 reward 평균, SWE는 resolved 비율이다. BFCL 진단은 분모에서 제외했다.

| 벤치마크 | 경로 | 기록 | 공식 채점 | 성공 | 점수 | 미채점 | 진단 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ifeval | B | 30 | 30 | 25 | 83.33% | 0 | 0 |
| ifeval | C | 30 | 29 | 28 | 96.55% | 1 | 0 |
| bfcl | B | 50 | 37 | 19 | 51.35% | 10 | 3 |
| bfcl | C | 50 | 35 | 10 | 28.57% | 12 | 3 |
| tau2 | B | 15 | 14 | 5 | 35.71% | 1 | 0 |
| tau2 | C | 15 | 14 | 7 | 50.00% | 1 | 0 |
| swebench | B | 5 | 4 | 0 | 0.00% | 1 | 0 |
| swebench | C | 5 | 5 | 0 | 0.00% | 0 | 0 |

## 동일 문제의 B/C 비교

양쪽 모두 공식 채점된 동일 ID만 비교한다. 트랙별 전체 유효 분모가 다를 수 있으므로 위 표와 구분한다.

| 벤치마크 | 공통 문제 수 | B | C | C−B (pp) |
| --- | --- | --- | --- | --- |
| ifeval | 29 | 86.21% | 96.55% | +10.34 |
| bfcl | 35 | 51.43% | 28.57% | -22.86 |
| tau2 | 13 | 30.77% | 53.85% | +23.08 |
| swebench | 4 | 0.00% | 0.00% | +0.00 |

## IFEval 세부 지표

| 경로 | Prompt strict | Prompt loose | Instruction strict | Instruction loose | 지시 수 |
| --- | --- | --- | --- | --- | --- |
| B | 83.33% | 86.67% | 84.44% | 86.67% | 45 |
| C | 96.55% | 96.55% | 97.62% | 97.62% | 42 |

## 사용량과 시간

아래 값은 저장된 최종 결과에서 확인된 합계다. 미확인 사용량은 0으로 대체하지 않았다. `measurement-summary.json`의 각 cost 항목에 누락 수가 있고, 호출별 보존 로그에서 복구한 관측 소계는 `known_usage_subtotal`/`usage_source`에 별도로 있다. 전체 경과 시간은 모델 생성 외 도구 실행·공식 평가·재시도 대기를 포함한다.

| 벤치마크 | 경로 | 입력 토큰 알려진 합 | 입력 누락 건 | 생성 토큰 알려진 합 | 생성 누락 건 | 경과 초 |
| --- | --- | --- | --- | --- | --- | --- |
| ifeval | B | 3394 | 0 | 161606 | 0 | 1397.20 |
| ifeval | C | 14040 | 1 | 97646 | 1 | 1272.20 |
| bfcl | B | 1076292 | 6 | 178189 | 6 | 1890.52 |
| bfcl | C | 611948 | 8 | 142732 | 8 | 3275.95 |
| tau2 | B | 2687043 | 0 | 411311 | 0 | 3835.63 |
| tau2 | C | 1785445 | 0 | 214742 | 0 | 2139.60 |
| swebench | B | 4022306 | 0 | 8527 | 0 | 338.42 |
| swebench | C | 1034773 | 0 | 14051 | 0 | 372.05 |

## 해석 범위

`formal_ready=false`와 `--allow-pilot`을 유지했다. 선택된 원본 부분집합의 로컬 프로토콜 결과이며 공식 전체 데이터셋/리더보드 결과가 아니다. τ²는 고정 v0.2.0 환경에서 GPT-OSS를 에이전트·사용자·judge에 사용하는 기존 로컬 프로토콜이다. 기본 GPT-4.1 사용자/temperature0 리더보드 조건과 같다고 주장하지 않는다. seed와 모든 샘플링 옵션의 backend 적용은 완전 검증되지 않았다. 단일 실행이며 통계적 우월성이나 컨텍스트만의 인과 효과를 주장하지 않는다.

## 근거

- [전체 JSON](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/normalized-results.json) / [JSONL](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/normalized-results.jsonl) / [CSV](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/normalized-results.csv): 각 문항의 점수·분류·사용량·최대 관측 컨텍스트·도구 호출·종료 원인·원본 경로.
- [measurement-summary.json](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/measurement-summary.json) / [paired-comparison.json](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/paired-comparison.json): 집계와 공통 ID 목록.
- [final-integrity.json](../../../../.tmp/iris-benchmark/revalidation-phase02/final-integrity.json) / [runtime-final.json](../../../../.tmp/iris-benchmark/revalidation-phase02/runtime-final.json): 최종 무결성과 실제 런타임.
- [실패·미채점 감사](03_FAILURE_AUDIT.md), [최종 인계](04_FINAL_HANDOFF.md).
