# Wave 1.9 Revalidation — 사전 검사와 개별 실행

2026-12-03 KST. 최종 실행 ID `wave19-revalidation-phase01-03`, IRIS C만 사용. 첫 실행의 설정/기록은 별도 보존한다.

## 데이터셋과 평가 환경

| 검사 | 결과 및 근거 |
|---|---|
| τ² 공식 소스 | v0.2.0, commit `f8de30c298689cbe0117d76a378e7315a17e5bd8`, package `0.2.1.dev0`. 278개 공식 default task 캐시의 SHA256 검증. |
| SWE 공식 소스 | SWE-bench 4.1.0, commit `726c5461e2ef52d83cf1ea2107870a8bb3328d57`. Linux evaluator의 실제 package version 4.1.0 확인. |
| SWE Verified 데이터 | `princeton-nlp/SWE-bench_Verified`, test 500개, revision `c104f840cc67f8b6eec6f759ebc8b2693d585d4a`. 기존 캐시 hash 검증. |
| 공식 소스 보존 | runner가 고정 revision 및 tracked diff 없음 확인. 공식 채점 소스 수정 없음. |
| Docker | 시작 당시 daemon 미실행 → 기존 Docker Desktop 시작 → Linux backend 확인. 기존 이미지·evaluator ID 재사용, 이미지 빌드/다운로드 없음. |
| 저장소 초기화 | 세 이미지 모두 기존 `git reset --hard base_commit` 후 HEAD 일치 및 `git status --porcelain` 빈 출력. `swe-preflight.json`의 이미지 초기 HEAD 불일치는 `swe-initialized.json`에서 실제 초기화 후 해소됨. |
| 격리 | 문제별 새 컨테이너/작업 디렉터리/worker/session. 모델 컨테이너 network disabled, 4 GiB/2 CPU, host 소스/정답 mount 없음. 채점 시에만 공식 test patch 접근. |
| τ² 경로 | 공식 UserSimulator/Orchestrator의 다중 턴 및 도구 사용. 모델 연결은 기존 로컬 GPT-OSS 프로토콜이며 공식 기본 GPT-4.1 프로토콜과 구분. |
| 토큰 | 131072 = 전체 입력110592 + 생성16384 + 안전4096. max_tokens, 실제 usage는 역할별 원본 ledger 기준. |
| 코드 검사 | 로그 보존 계약 4 failed → 직접 관련 코어/어댑터 39 passed. 전체 저장소 테스트 없음. |

## 실행 전 고정한 문제

| 벤치마크 | ID | 선정 근거 |
|---|---|---|
| τ² airline | `airline:12` | 과거 C context 실패 |
| τ² retail | `retail:20` | 과거 B/C context 실패 |
| τ² telecom | `telecom:[service_issue]airplane_mode_on\|break_apn_settings\|unseat_sim_card[PERSONA:None]` | 과거 C native callback 연결 실패 및 이후 복구 이력 |
| SWE | `astropy__astropy-13236` | 과거 context/무패치 실패 |
| SWE | `django__django-15629` | 과거 정상 채점 모델 실패 |
| SWE | `pallets__flask-5014` | 과거 C context 실패 |

선정은 실행 전 `selection.json`에 저장했다. 기존 공식 dataset/평가기/준비 이미지를 재사용하고 B raw 비교·BFCL·IFEval·다른 모델은 실행하지 않는다.

SWE의 prediction 필드와 Docker 채점/보고서 의미는 [공식 평가 안내](https://www.swebench.com/SWE-bench/guides/evaluation/)도 대조했다. 실제 실행 동작의 기준은 위에 고정한 4.1.0 소스다. τ²의 `run_task(llm_user=...)`는 사용자 모델을 지정할 수 있는 공식 API이며 이번에는 기존 로컬 연결을 그대로 사용했다. 기본 GPT-4.1 조건과 동일한 결과라고 해석하지 않는다.

## 원본 저장 위치

- `.tmp/iris-benchmark/runs/wave19-revalidation-phase01-01/manifest.json`
- 같은 run의 `items/*.json`, `results.jsonl`, `work/*/attempt-*/`.
- 각 worker의 `official.stdout.log`, `official.stderr.log`, 역할별 `model-calls.jsonl`, `agent.log`.
- SWE의 `model.patch`, `prediction.json`, `swe-evaluator.*.log`, `logs/run_evaluation/` 아래 공식 report/test output.
- `.tmp/iris-benchmark/revalidation-phase01/`: 초기 환경, runtime 로그, 소스 식별, 회귀 결과, 실행 로그 및 감사 기록.

## 개별 결과 — Phase 03 완료 후 고정 조건 재측정

최종 실행 `wave19-revalidation-phase01-03`. 아래 점수는 실제 공식 평가기 출력이다. 이전 실행과 합산하지 않는다. τ²는 기존 로컬 GPT-OSS 사용자 프로토콜의 raw reward이며 기본 GPT-4.1 리더보드 점수와 구분한다.

| 문제 | 분류 | 공식 점수 | 입력/생성(에이전트) | 전체 역할 입력/생성 | 최대 관측 context | 시간(초) |
|---|---|---|---|---|---:|---:|
| `airline:12` | MODEL_FAIL | 0.0 | 64310/12865 | 68157/17025 | 10406 | 156.89 |
| `retail:20` | MODEL_FAIL | 0.0 | 89588/7774 | 108137/25425 | 6801 | 245.58 |
| `telecom:[service_issue]airplane_mode_on\|break_apn_settings\|unseat_sim_card[PERSONA:None]` | MODEL_FAIL | 0.0 | 162196/6841 | 201591/13560 | 10299 | 140.94 |
| `astropy__astropy-13236` | MODEL_FAIL | 0 | 209094/5563 | 209094/5563 | 11380 | 135.00 |
| `django__django-15629` | MODEL_FAIL | 0 | 1261/54 | 1261/54 | 1315 | 28.89 |
| `pallets__flask-5014` | MODEL_FAIL | 0 | 530616/16862 | 530616/16862 | 20030 | 178.06 |

누적 입력은 호출별 usage의 합이며 컨텍스트 길이가 아니다. 최대 관측 context는 한 호출의 prompt_tokens + completion_tokens 최댓값이다. 모든 역할을 포함하며, usage 누락 호출이 있으면 정확한 최대치를 보증하지 않는다. 토큰 미측정값은 null로 유지한다.

### airline:12

공식 DB 불일치. 수하물 갱신 작업을 실행하지 않고 human transfer로 종료했다.

- 공식 평가 완료: True; 종료 원인: `user_stop`.
- 모델 호출: 에이전트 14, 전체 역할 19; 최대 관측 입력 10385; usage 불완전 호출 0.
- 에이전트 도구 10: 확인 성공 4, 실패 0, 내부 discovery 등 결과 미검증 6. 미검증을 성공에 합산하지 않는다.
- 공식 메시지 18; 역할별 {"assistant": 9, "user": 5, "tool": 4}. 사용자 simulator 도구 호출 0.
- 공식 환경 최종 상태: 아래 workspace의 `official-final-state.json`. 공식 Environment.set_state로 보존된 trajectory를 재생하고 모든 tool response 일치를 검사했다. 추가 모델 추론이나 재채점은 없다.
- reward 근거: `{"DB": 0.0, "COMMUNICATE": 1.0}`.
- 원본 item: `.tmp\iris-benchmark\runs\wave19-revalidation-phase01-03\items\850d0278e5439a6371efe56cc05dbac0aefc8fed438d68cfdfb7747b729faeec.json`.
- workspace/로그: `.tmp\iris-benchmark\runs\wave19-revalidation-phase01-03\work\c22c3f1fa43fe6b4123cfd9e3698e24e4567ea69bd8229391b19a40d5934ec0d\attempt-1`.

### retail:20

공식 DB 불일치. 조회는 수행했지만 목표 주문 항목 변경을 실행하지 않았다.

- 공식 평가 완료: True; 종료 원인: `user_stop`.
- 모델 호출: 에이전트 21, 전체 역할 34; 최대 관측 입력 6011; usage 불완전 호출 0.
- 에이전트 도구 9: 확인 성공 5, 실패 0, 내부 discovery 등 결과 미검증 4. 미검증을 성공에 합산하지 않는다.
- 공식 메시지 36; 역할별 {"assistant": 18, "user": 13, "tool": 5}. 사용자 simulator 도구 호출 0.
- 공식 환경 최종 상태: 아래 workspace의 `official-final-state.json`. 공식 Environment.set_state로 보존된 trajectory를 재생하고 모든 tool response 일치를 검사했다. 추가 모델 추론이나 재채점은 없다.
- reward 근거: `{"DB": 0.0, "COMMUNICATE": 1.0}`.
- 원본 item: `.tmp\iris-benchmark\runs\wave19-revalidation-phase01-03\items\a42f46063c25514773ac5314fe76f3041f7f724912e445ba0ed710f904b39d4c.json`.
- workspace/로그: `.tmp\iris-benchmark\runs\wave19-revalidation-phase01-03\work\673833af1ee35b9c19e9e2e151d1f9a13b01aa4901a12facb2ef1b15a2db22cf\attempt-1`.

### telecom:[service_issue]airplane_mode_on|break_apn_settings|unseat_sim_card[PERSONA:None]

공식 service-status assertion이 실패했다. 실제 최종 환경은 연결 상태가 아니며 human transfer 후 user_stop으로 끝났다.

- 공식 평가 완료: True; 종료 원인: `user_stop`.
- 모델 호출: 에이전트 21, 전체 역할 34; 최대 관측 입력 9719; usage 불완전 호출 0.
- 에이전트 도구 15: 확인 성공 7, 실패 2, 내부 discovery 등 결과 미검증 6. 미검증을 성공에 합산하지 않는다.
- 공식 메시지 42; 역할별 {"assistant": 17, "user": 13, "tool": 12}. 사용자 simulator 도구 호출 4.
- 공식 환경 최종 상태: 아래 workspace의 `official-final-state.json`. 공식 Environment.set_state로 보존된 trajectory를 재생하고 모든 tool response 일치를 검사했다. 추가 모델 추론이나 재채점은 없다.
- reward 근거: `{"ENV_ASSERTION": 0.0}`.
- 원본 item: `.tmp\iris-benchmark\runs\wave19-revalidation-phase01-03\items\ef9bb23c7bfdb112bbf3c74f268b83d09ad425bd0522a90d4a779becd4fd8d8d.json`.
- workspace/로그: `.tmp\iris-benchmark\runs\wave19-revalidation-phase01-03\work\750426afdeeae9b2cfaec5bafcf8d6189dc810a7b2a5ae410f38052d415a265d\attempt-1`.

### astropy__astropy-13236

파일 탐색/읽기와 pytest 실행은 실제 도구 기록에 있다. 최종 provider 응답은 tool_calls 없는 일반 텍스트의 도구 호출 모양 JSON이며 finish_reason=stop이다. 최종 diff는 비어 있고 공식 목표 테스트 2개는 실패했다.

- 공식 평가 완료: True; 종료 원인: `normal_final`.
- 모델 호출: 에이전트 33, 전체 역할 33; 최대 관측 입력 11078; usage 불완전 호출 0.
- 에이전트 도구 30: 확인 성공 15, 실패 4, 내부 discovery 등 결과 미검증 11. 미검증을 성공에 합산하지 않는다.
- patch 0 bytes; 실제 비어 있지 않은 패치 생성 False; 공식 patch 적용 필드 True.
- diff에 포함된 수정 파일: `[]`. 빈 목록은 최종 diff에 남은 수정이 없다는 뜻이며 임시 수정 여부를 추정하지 않는다.
- 공식 테스트: `{"FAIL_TO_PASS": {"success": 0, "failure": 2}, "PASS_TO_PASS": {"success": 644, "failure": 0}, "FAIL_TO_FAIL": {"success": 0, "failure": 0}, "PASS_TO_FAIL": {"success": 0, "failure": 0}}`.
- 공식 report: `.tmp\iris-benchmark\runs\wave19-revalidation-phase01-03\work\6de91b2e1d9c03c09abc9fc811c0b358c1c752ebe8a7870a75e520e9c03043d8\attempt-1\logs\run_evaluation\wave19-revalidation-phase01-03-C\iris-C\astropy__astropy-13236\report.json`. 같은 평가 디렉터리에 `test_output.txt`, `run_instance.log`가 있으며 workspace에 `model.patch`, `prediction.json`, `swe-evaluator.stdout.log`, `swe-evaluator.stderr.log`를 보존했다.
- 원본 item: `.tmp\iris-benchmark\runs\wave19-revalidation-phase01-03\items\bdb6396bd5aa13e981a5b8fffbd628e7230d27b3bdb818100a66cc875ca43791.json`.
- workspace/로그: `.tmp\iris-benchmark\runs\wave19-revalidation-phase01-03\work\6de91b2e1d9c03c09abc9fc811c0b358c1c752ebe8a7870a75e520e9c03043d8\attempt-1`.

### django__django-15629

첫 provider 응답이 tool_calls 없는 일반 텍스트의 tool_search 모양 JSON, finish_reason=stop으로 끝났다. 실제 도구 호출과 patch가 없으며 공식 목표 테스트 2개가 실패했다.

- 공식 평가 완료: True; 종료 원인: `normal_final`.
- 모델 호출: 에이전트 1, 전체 역할 1; 최대 관측 입력 1261; usage 불완전 호출 0.
- 에이전트 도구 0: 확인 성공 0, 실패 0, 내부 discovery 등 결과 미검증 0. 미검증을 성공에 합산하지 않는다.
- patch 0 bytes; 실제 비어 있지 않은 패치 생성 False; 공식 patch 적용 필드 True.
- diff에 포함된 수정 파일: `[]`. 빈 목록은 최종 diff에 남은 수정이 없다는 뜻이며 임시 수정 여부를 추정하지 않는다.
- 공식 테스트: `{"FAIL_TO_PASS": {"success": 0, "failure": 2}, "PASS_TO_PASS": {"success": 115, "failure": 0}, "FAIL_TO_FAIL": {"success": 0, "failure": 0}, "PASS_TO_FAIL": {"success": 0, "failure": 0}}`.
- 공식 report: `.tmp\iris-benchmark\runs\wave19-revalidation-phase01-03\work\5fd23adda10e978e48c5a16541dbe60b32db628c5274d59a0aa0498e937879dc\attempt-1\logs\run_evaluation\wave19-revalidation-phase01-03-C\iris-C\django__django-15629\report.json`. 같은 평가 디렉터리에 `test_output.txt`, `run_instance.log`가 있으며 workspace에 `model.patch`, `prediction.json`, `swe-evaluator.stdout.log`, `swe-evaluator.stderr.log`를 보존했다.
- 원본 item: `.tmp\iris-benchmark\runs\wave19-revalidation-phase01-03\items\76e8675cfb4fc8d7ddf5e07c4d874a734c9d601c3df7b3161302a481dfdebe77.json`.
- workspace/로그: `.tmp\iris-benchmark\runs\wave19-revalidation-phase01-03\work\5fd23adda10e978e48c5a16541dbe60b32db628c5274d59a0aa0498e937879dc\attempt-1`.

### pallets__flask-5014

run_command의 sed 수정이 실제 적용되어 src/flask/blueprints.py의 611-byte patch가 생성됐고 공식 patch 적용은 성공했다. 그러나 patch가 들여쓰기와 줄바꿈을 깨뜨려 line 194 SyntaxError를 만들었다. 공식 pytest는 conftest import/수집 단계에서 중단했다. report의 FAIL_TO_PASS 1개와 PASS_TO_PASS 59개 실패는 공식 미통과 판정이며 개별 테스트 60개가 모두 실행됐다는 뜻이 아니다. 이는 모델 patch의 오류이고 환경/평가기 실행 장애가 아니다.

- 공식 평가 완료: True; 종료 원인: `normal_final`.
- 모델 호출: 에이전트 59, 전체 역할 59; 최대 관측 입력 18800; usage 불완전 호출 0.
- 에이전트 도구 55: 확인 성공 19, 실패 11, 내부 discovery 등 결과 미검증 25. 미검증을 성공에 합산하지 않는다.
- patch 611 bytes; 실제 비어 있지 않은 패치 생성 True; 공식 patch 적용 필드 True.
- diff에 포함된 수정 파일: `["src/flask/blueprints.py"]`. 빈 목록은 최종 diff에 남은 수정이 없다는 뜻이며 임시 수정 여부를 추정하지 않는다.
- 공식 테스트: `{"FAIL_TO_PASS": {"success": 0, "failure": 1}, "PASS_TO_PASS": {"success": 0, "failure": 59}, "FAIL_TO_FAIL": {"success": 0, "failure": 0}, "PASS_TO_FAIL": {"success": 0, "failure": 0}}`.
- 공식 report: `.tmp\iris-benchmark\runs\wave19-revalidation-phase01-03\work\b7cb2431fa2430d8696fb71ef36072dde6e6c2a25d87b73a0ab00025514fdf80\attempt-1\logs\run_evaluation\wave19-revalidation-phase01-03-C\iris-C\pallets__flask-5014\report.json`. 같은 평가 디렉터리에 `test_output.txt`, `run_instance.log`가 있으며 workspace에 `model.patch`, `prediction.json`, `swe-evaluator.stdout.log`, `swe-evaluator.stderr.log`를 보존했다.
- 원본 item: `.tmp\iris-benchmark\runs\wave19-revalidation-phase01-03\items\146b5fbdd2850521369c03a447b3686f9e03842c224dc5e9139bdd555b029a20.json`.
- workspace/로그: `.tmp\iris-benchmark\runs\wave19-revalidation-phase01-03\work\b7cb2431fa2430d8696fb71ef36072dde6e6c2a25d87b73a0ab00025514fdf80\attempt-1`.

## 무결성 및 이전 시도

실행 후 소스/설치 Core/runtime/6개 결과 검사는 `{"source_unchanged": true, "installed_core_unchanged": true, "installed_manifest_matches_vendor": true, "runtime_ready": true, "all_six_results": true}`. 근거는 `resumed-final-audit.json`. 새 소스 고정 후 원본 Python 파일 변경은 없다.

첫 실행 `wave19-revalidation-phase01-01`의 airline PASS, retail ENV_FAIL, telecom TIMEOUT, SWE 3개 중단 기록은 그대로 보존했다. 이 실행은 설치 이전 및 실행 중 소스 변동이 있어 최종 집계에서 제외한다. 별도 `wave19-revalidation-phase01-grading-02`는 보존된 SWE patch 3개의 CPU 공식 복구 채점(모두 resolved=false), 새 추론 0회다. `wave19-revalidation-phase01-retail-02`는 준비만 했으며 NOT_RUN이다.

최종 기계 판독 자료: 최종 run의 `normalized-results.json`, `normalized-results.jsonl`. 원본 `items/`, `results.jsonl`, `manifest.json`, 역할별 `model-calls.jsonl`은 변경하지 않았다.
