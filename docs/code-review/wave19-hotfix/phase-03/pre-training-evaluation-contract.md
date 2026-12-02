# IRIS MK1 학습 전후 평가 계약

계약 날짜: 2026-12-02 KST. **계약은 고정했지만 Base 성능은 아직 확정되지 않았다.** `evaluation-manifest.json`이 가리키는 canonical runner manifest, `selection.json`, `baseline-profile.json`, `source-identity.json`을 함께 보존한다. 공식120건이 완료되거나 명시적으로 범위를 재계약하기 전에는 이를 측정 완료 baseline이라고 부르지 않는다.

## 비교 대상과 변경 허용 범위

1. GPT-OSS 20B Base: 현재 digest `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe`, MXFP4.
2. IRIS MK1 QLoRA: artifact/adapter/base dependency, merge 여부, 파일 hash/digest는 실제 모델이 만들어진 뒤 기록한다. 지금 임의 digest나 성능을 채우지 않는다.
3. IRIS MK1-QAT 후보: 실제 quantization/파일 hash/digest 및 calibration provenance를 기록한다. QAT 학습·병합은 이번 범위 밖이다.

기본 주 비교는 **같은 IRIS Track C에서 Agent의 모델 artifact만 교체**한다. Raw Track B를 추가 비교한다면 같은 고정 문항/예산으로 별도 보고한다. 허용 변경은 모델 artifact/파일·digest 및 그 모델을 가리키는 endpoint/별칭 같은 배포 메타데이터다. 가중치 형식 차이는 명시하고 컨텍스트·KV·코드·프롬프트 변경을 모델 변경에 섞지 않는다.

| 고정 항목 | 계약 |
|---|---|
| Agent 구현 | 현재 `code_version=0f3bb0df9b5c446678bc04ad6338e9a26db326d872d9cc855afb6e64ca8279f6`, source snapshot 및 installed-Core hash |
| 문항 | selection.json의 동일60개, linked30/new30, B/C 각60 |
| 작업 지시 | 공식 public prompt와 동일 공통 SWE coding contract. 문제별 힌트 금지 |
| 도구 | 공식 도구 환경/스키마 및 C의 같은 discovery/native/Artifact bridge. 문항별 독립 workspace/grant |
| 평가기 | canonical manifest의 official git revision/source hash/package/image pin. 공식 reward 변경 금지 |
| Simulator / Judge | Base GPT-OSS 20B, 현재 원본 digest, High/128K/Q8/temp1/top_p1/seed123. 모델 비교 시 그대로 유지 |
| Context / KV | 131072 / q8_0, Parallel1, 모델 동시 GPU 실행 금지 |
| 생성 | 호출당 최대16384, input reserve110592, safety4096 |
| IFEval | model8 / tool0 / 300초 / 생성 합계131072 |
| BFCL | model40 / tool64 / 600초 / 생성 합계131072 |
| Tau2 | Agent/Simulator/Judge 각각 model60 / tool80 / 생성 합계262144, 전체 문항900초 worker 상한 및 종료 여유90초 |
| SWE | model60 / tool80 / 1800초, 생성 합계262144. 그 안에서 grading600초 예약 |
| 전체 운영 | 4시간 누적 상한, checkpoint/resume. 끝난 문항 반복 금지 |
| Sampling | temp1/top_p1/seed123. seed backend 결정론 UNVERIFIED, 주장 금지 |
| 압축/결과 | benchmark compression off, history 보존 + C Artifact projection. 원본 도구 결과/patch/공식 채점 로그 보존 |
| 개인 데이터 | 별도 HOME/session/workspace, Memory/Wiki/기존 채팅 유입 금지 |

현재 Base runner는 local `gpt-oss:20b` 별칭과 동일 Base provider를 Agent/Simulator/Judge에 사용한다. **MK1을 단순히 이 모델 태그에 덮어써서 세 역할을 모두 바꾸면 본 계약 위반**이다. MK1 실제 평가 전에는 고정 Base Simulator/Judge의 별도 공급 및 순차 실행을 검증해야 한다. 이 역할 분리 운영의 MK1 실물 검증은 PENDING이며, 이번 작업에서 범용 모델 프로필이나 다중 GPU 실행기를 만들지 않았다. 그 과정에서 evaluator/adapter 코드를 바꿔야 한다면 같은 새 코드로 Base를 먼저 새 run ID에서 측정하여 세 모델의 비교 코드를 일치시킨다. 현재 코드와 다른 점수를 동일 조건으로 합산하지 않는다.

## SWE 공통 작업 계약

공식 problem_statement 앞에 양 트랙 모두 다음 문장을 동일하게 붙인다. 실제 문자열은 `iris/benchmark/swe_adapter.py::CODING_CONTRACT`와 profile에 고정되어 있다.

> Work in the provided repository. Find the cause of the issue and actually modify the necessary source files. Run relevant tests where possible. Inspect the actual changes and patch. Finish with the changes and verification results supported by execution evidence.

공식 정답 patch/숨겨진 테스트는 모델 입력에 제공하지 않는다. 모델 작업이 끝난 후 공식 Linux grading harness에서만 사용한다. 설명·제안·완료 선언만으로 resolved를 주지 않는다. 작업 오류 때도 가능한 partial patch를 보존한다. 공통 계약 이전의32K SWE 점수와 완전히 동일 조건이라고 표현하지 않는다.

## 학습 데이터 전달

Phase02 [`training-contract-delta.md`](../phase-02/training-contract-delta.md)를 참조한다. 기존132개 tool name/parameter schema는 유지되며 새 artifact_read 및 명확해진 결과 조회 설명만 독립 합성 예시에 반영한다. 기존 데이터셋 전체 재제작을 요구하지 않는다. 이번 benchmark 전용 Artifact 연결, SWE 공통 지시, 실패 role 기록은 제품의 새 도구 이름을 추가하는 변경이 아니다.

공식 문제, 정답, trajectory, 그 변형 및 평가 raw 결과를 학습 export로 제공하지 않는다. 모든 새 결과는 training_eligible=false다. IRIS-Model의 데이터·가중치·설정은 이번에 수정하지 않았다.

## QAT 이후 F16/Q8/Q4 비교 방법 — 이번 실행 없음

모델 artifact를 고정하고 동일 평가 계약의 KV만 F16/Q8/Q4로 각각 새 run ID/profile에 고정한다. 먼저 짧은 무결성·형식·native-call smoke와 실제 할당/Commit을 확인한다. 들어가지 않는 조합은 ENVIRONMENT/BLOCKED로 기록하고 context를 몰래 줄이지 않는다. 같은 문항·코드·seed/예산·Simulator/Judge에서 채점된 공통 문항의 점수와 전체 계획 coverage를 각각 보고한다. 가중치 QAT 효과와 KV precision 효과를 별도 축으로 구분한다. 단일 비교에서 둘을 함께 바꾸고 한 요인의 효과라고 주장하지 않는다.

이번 Phase03에서는 이 전체 조합 평가, QAT/QLoRA 학습, 모델 병합, 클라우드 비교를 실행하지 않았다.
