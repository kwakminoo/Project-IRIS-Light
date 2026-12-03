# Wave 1.9 Revalidation Phase 02 — 원본 본측정

2026-12-03 KST. 사용자가 검증된 설정으로 본측정을 요청했고, 실제 GPT-OSS 원본 문제·시나리오가 있으면 그것을 재사용하도록 지정했다.

`wave19-initial-01`~`05`의 실제 200개 고유 (benchmark, task_id, track) 레코드와 사전 고정 `docs/code-review/wave19/initial-selected-ids.json`을 대조했다. 원본 100문제: IFEval 30(25범주), BFCL 50(23범주), τ² 15(도메인별5), SWE Verified 5(repository별1). B(raw GPT-OSS)와 C(IRIS GPT-OSS) 각100회다. 준비만 했던 hotfix의 60문제/120회 계획을 원본 실행으로 혼동하지 않는다.

## 고정 조건

Phase01 `resumed-profile.json`을 byte 단위로 복사했다. GPT-OSS20B/High, 실제131072 context, 입력110592, 생성16384, 안전4096, Q8 K/V, FA ON, parallel1, 같은 source/Core/provider/model/evaluator를 사용한다. 모델·소스·채점·문제별 지시를 변경하지 않는다. 기존 테스트80개는 소스 해시가 동일해 재사용한다. 본측정은 독립 run/worker/workspace/session에서 새로 실행하며 Phase01 점수를 합산하지 않는다.

원본과 동일한 runner initial 선택·B/C 교대 순서, 기존7시간 운영 상한을 사용한다. 문항별 상한은 Phase01과 같고 설정을 축소하지 않는다. 원본32K 결과와의 점수 차이를 컨텍스트만의 효과로 해석하지 않는다. `formal_ready=false`, `--allow-pilot`은 동일하며 공식 전체 데이터셋/리더보드 점수라고 주장하지 않는다. τ²는 기존 로컬 GPT-OSS 사용자·judge 프로토콜이다.

## 결과 계약

- PASS/MODEL_FAIL/SYSTEM_FAIL/EVALUATOR_FAIL/ENV_FAIL/TIMEOUT/INVALID를 공식 점수와 별도로 기록한다. 미측정은 null이고 0점으로 대체하지 않는다.
- BFCL format_sensitivity 3문제×2=6건은 원본 비채점 진단이다. 별도 진단 결과를 남기고 공식 accuracy에서 제외한다.
- BFCL web_search_base/web_search_no_snippet/memory_vector 각2문제×2=12건은 현재 로컬 경계에서 환경 미지원이다. 다른 문항으로 교체하거나 0점으로 채우지 않는다. 실제 runner 결과를 ENV_FAIL로 보고한다.
- 공식 채점 대상194건 중 환경 차단12건이 예상되므로 200건 실행 완료와 200건 공식 채점 완료를 구분한다. 알려진 차단을 숨겨 전체 정상 완료로 표시하지 않는다.
- 실제 모델 오답·잘못된 도구 인자·무패치·구문 오류는 고치지 않는다. 측정 시스템 결함이 확인되면 원본을 보존하고 수정/재검증 범위를 별도로 기록한다.
- B/C 비교는 양쪽 모두 공식 채점된 동일 문제만 계산한다. 전체 계획 대비 coverage와 각 트랙의 유효 채점 성능을 함께 제시한다.

## 근거

`measurement-contract.json`, byte-identical `profile.json`, `original-selected-ids.json`. `.tmp/iris-benchmark/revalidation-phase02/original-execution-provenance.json`에 원본 200개 경로/hash가 있다. `preflight-ready.json`은 현재 source/Core 일치 및 runtime/image/resource 검증이다.
