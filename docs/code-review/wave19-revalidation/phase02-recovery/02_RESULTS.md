# Phase 02 — 제한 재측정 결과

2026-12-04 KST. 영향받은 BFCL C 미채점 **6/6건 실행·기록 완료**. 공식 채점 2건, 미채점 4건. 원본 실행의 결과·집계·manifest 211개 파일은 SHA-256이 모두 일치한다.

| 항목 | 기존 종료 | 새 종료 | 공식 점수 | 호출 수 | 기존→새 시간(초) |
| --- | --- | --- | --- | --- | --- |
| memory_kv_52-healthcare-22 | BUDGET_EXCEEDED | INVALID / BUDGET_EXCEEDED | 미채점(null) | 40 | 580.2 → 335.0 |
| memory_rec_sum_11-customer-11 | TIMEOUT | INVALID / BUDGET_EXCEEDED | 미채점(null) | 40 | 608.2 → 216.4 |
| multi_turn_long_context_43 | EVALUATOR | MODEL_FAIL / MODEL | 0 | 25 | 141.2 → 67.6 |
| memory_kv_153-notetaker-23 | BUDGET_EXCEEDED | INVALID / BUDGET_EXCEEDED | 미채점(null) | 40 | 466.6 → 326.8 |
| memory_rec_sum_148-notetaker-18 | BUDGET_EXCEEDED | INVALID / BUDGET_EXCEEDED | 미채점(null) | 40 | 485.3 → 208.9 |
| multi_turn_miss_func_17 | EVALUATOR | MODEL_FAIL / MODEL | 0 | 23 | 69.3 → 56.0 |

## 모델 실패와 측정 장애

- `multi_turn_long_context_43`: 공식 accuracy=0, MODEL_FAIL. 공식 사유: `multi_turn:instance_state_mismatch`. Model instance for MessageAPI does not match the state with ground truth instance.
- `multi_turn_miss_func_17`: 공식 accuracy=0, MODEL_FAIL. 공식 사유: `multi_turn:execution_response_mismatch`. Model response execution results so far does not contain all the ground truth response execution results for turn 3.

미채점 4건은 공식 점수를 추정하지 않았다. 세부 종료 사유는 위 표와 JSON에 보존했다. 예산 종료는 고정된 측정 제한이며 모델 오답으로 집계하지 않는다. 원본에서 TIMEOUT으로 기록된 항목도 원본을 수정하지 않고 새 실행의 종료 사유와 나란히 표시했다.

시간은 각 실행에서 관측한 값이다. 동일한 샘플링 요청 설정이어도 응답·도구 경로가 달라질 수 있으므로 시간 차이를 모두 재시도 제거의 효과로 단정하지 않는다. 불필요한 재시도 제거는 별도 로그로 검증했다.

## 최종 검증

- 새 manifest와 원본은 run ID, 수정 소스 해시 및 프로필의 해당 해시 외에 동일하다. 모델·요청 설정·항목별 40/64/600초 제한·데이터셋·공식 평가기·설치 Core·패키지가 일치한다.
- 6건 모두 새 실행에서 한 번씩만 실행했다. 기존 유효 점수와 대상 외 항목은 재실행하지 않았다.
- 6건의 `official-result.json`, 표준출력, raw 결과의 점수·성공 여부·호출 기록이 일치한다.
- 자동 복구 루프 0회. 예산 소진 항목마다 재시도 불가 오류 1회이며, 40회 모델 호출 후 미채점 null로 종료했다.
- set 직렬화 오류 없음. 소스·Provider 바이너리 고정 및 최종 런타임 검사 통과.
- 수정 관련 54개 고유 검사(57회 실행), 실제 로컬 모델/Core 정상 응답과 예산 거절 검사 통과. 근거는 `01_FIX_AND_SCOPE.md` 참조.

수정 소스 SHA-256: `44cad51857e2725299fddfc888d855a6d488adec74a3171712265b60a5d39430`.

## 남아 있는 작업과 생략 범위

- 같은 40회 예산에서 끝나지 않은 메모리 시나리오는 미채점으로 남는다. 이들의 공식 점수를 얻으려면 별도의 예산/프로토콜 변경 검토와 새로운 실행이 필요하다.
- 기존 IFEval 생성 시간 제한, 미지원 외부 서비스/encoder, 컨텍스트 사전 제한, 빈 모델 응답 등 대상 외 한계는 이번 수정 범위에 포함하지 않았다.
- 공식 리더보드 준비 여부는 계속 false이다. 모델 품질 개선이나 정답 보정은 수행하지 않았다.
- Ponytail 원칙에 따라 새 의존성·Core 변경·새 평가 엔진·전체 재측정·학습·다른 모델·클라우드 추론은 추가하지 않았다.

## 기록

[원본/재측정 6건 비교](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-recovery-01/recovery-comparison.json), [새 정규화 결과](../../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-recovery-01/normalized-results.json), [최종 무결성](../../../../.tmp/iris-benchmark/revalidation-phase02-recovery/final-integrity.json), [최종 런타임](../../../../.tmp/iris-benchmark/revalidation-phase02-recovery/runtime-final.json), [고정 범위](measurement-contract.json), [수정 및 검사](01_FIX_AND_SCOPE.md).
