# Phase 02 — 최종 인계

**계획한 원본100문제×B/C200건 실행 및 기록 완료.** 공식 유효 채점168건, 진단6건, 미채점26건. 미채점이 남아 있으므로 전체 정상 채점 완료나 공식 리더보드 준비 완료로 해석하지 않는다.

## 검증

| 최종 검사 | 결과 |
| --- | --- |
| all_original_records | PASS |
| source_unchanged | PASS |
| installed_core_unchanged | PASS |
| installed_manifest_matches_vendor | PASS |
| profile_identical | PASS |
| selection_identical | PASS |
| effective_profiles_identical | PASS |
| dataset_hashes_identical | PASS |
| official_sources_identical | PASS |
| original_raw_preserved | PASS |
| current_raw_integrity | PASS |
| unscored_is_null | PASS |
| lost_result_usage_not_zero | PASS |
| scored_tau_states_exported | PASS |
| swe_exact_saved_patch_submitted | PASS |
| swe_official_reports_present | PASS |
| six_diagnostics | PASS |
| no_formal_leaderboard_claim | PASS |

최종 런타임 점검 사유: `[]`. Provider 바이너리 동일: `True`. 실제 환경 관측 시각: `2026-12-04T02:21:33.594427+09:00`.

동일 소스에 대해 Phase01 관련 검사80개 통과 근거를 재사용했으며 수백 개 전체 회귀를 반복하지 않았다. 이번에는 실제 본측정200건, observer 분류 재현/수정 검사, 유실 결과의 ledger 관측값 검사, τ²28건 상태 재생, SWE9건 공식 보고서·patch 일치, 최종 무결성 검사를 수행했다. 런타임 소스 변경은 없었다.

## 남아 있는 작업

1. 로컬 benchmark budget 종료를 Core가 retryable provider500으로 취급하는 문제를 별도 단계에서 수정·회귀 검증해야 한다. 현재 소요 시간에는 재시도 대기가 포함돼 있다.
2. BFCL 공식 결과의 set 자료형을 손실 없이 저장하고 출력 전에 결과를 영속화하는 오류 수정을 별도 단계에서 수행해야 한다. 미채점 점수를 추정하거나 원본을 덮어쓰면 안 된다.
3. 보수적 컨텍스트 추정으로 막힌 Django B와 미지원 외부 서비스/encoder 범위는 현재 설정의 측정 한계로 남는다. 설정·환경 변경 후 재측정은 별도 cohort로 기록해야 한다.
4. 빈 모델 응답·무패치·오답 자체는 모델 행동이며 benchmark 특화 정답 규칙으로 수정하지 않았다.

## 변경 범위와 생략 범위

`phase02/`의 계획·프로필 복사·결과 보고서와 기존 `.tmp/iris-benchmark` artifact 저장소에 실행/집계/검증 도구 및 근거만 추가했다. 원본100문제와 Phase01 검증 설정을 유지했다. Ponytail 원칙에 따라 새 의존성·새 벤치마크 엔진·학습·다른 모델·클라우드 추론·전체 데이터셋 평가·성능 튜닝은 수행하지 않았다.

보고서: [결과](02_RESULTS.md), [실패 감사](03_FAILURE_AUDIT.md), [범위·원본 근거](01_PLAN_AND_PROVENANCE.md). 기계 판독 결과: [normalized-results.json](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/normalized-results.json). 실행과 원본 보존 증거: [final-integrity.json](../../../../.tmp/iris-benchmark/revalidation-phase02/final-integrity.json).
