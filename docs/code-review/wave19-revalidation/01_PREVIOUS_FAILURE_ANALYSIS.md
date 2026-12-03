# Wave 1.9 Revalidation — 이전 실패 분석

2026-12-03 KST. 기존 `docs/code-review/wave19*` 보고서 구조를 유지한다. 이번 범위는 Phase 01의 6개 실행 준비 검증이며 전체 본측정이 아니다. 원본 기록은 수정하지 않는다.

## 단계 및 검증

1. 기존 결과·데이터셋·실제 런타임 조사. 시작 당시 Docker API 연결 실패 및 GPT-OSS 미로딩을 관측했다.
2. 원본 평가 출력 보존 계약: `tests/test_wave19_revalidation.py` 4개 실패 → 실행기 두 경계의 stdout/stderr 저장만 추가 → 직접 관련 39개 검사 통과.
3. `selection.json`의 τ² 3개/SWE 3개, IRIS C 경로만 실행. 새 run ID와 프로필을 실행 전에 동결한다. 모델 오답은 수정·재시도하지 않는다.
4. 개별 원본 근거와 실행 조건을 감사하고 Phase 02 gate를 판정한다.

## 과거 0점의 구분

로컬 artifact 저장소의 이전 τ²/SWE 개별 레코드 74개를 확인했다. 동일 문제의 재실행과 B/C를 포함하므로 성능 표본 수나 독립 문제 수가 아니다.

| 벤치마크 | 기록 | 공식 결과 있음 | 공식 결과 없음 |
|---|---:|---:|---:|
| τ² | 56 | 25: PASS 8, MODEL 0점 17 | 31 |
| SWE Verified | 18 | 9: MODEL 0점 9 | 9 |

따라서 “이전 점수가 모두 실행 실패로 인한 0점”이라는 전제는 원본과 다르다. 위 공식 결과 있음은 저장된 `official` 객체 기준이며, 이전 개별 실험의 프로토콜 적합성까지 소급 보증하지 않는다. 미측정은 null이며 0점으로 보충하지 않는다.

| 원인 | 원본 증거와 현재 처리 |
|---|---|
| 컨텍스트 부족 | τ² 21건, SWE 3건 CONTEXT. 초기 런타임 context 32,768, 생성 상한 16,384, 안전 여유 1,024 → 입력 예산 15,360. 누적 입력 토큰은 단일 컨텍스트 크기가 아니다. 현재 131,072 프로필로 재검증한다. |
| τ² cloud 경로/역할 미연결 | 초기 OpenAI 인증 오류 2건, `communicate_info_eval` 역할 누락 2건. 현재 loopback-only 연결, 외부 completion 거부, 역할별 LocalSession과 기존 공식 버전을 재사용한다. |
| τ² native 도구 전달 | `native adapter could not match the official tool call`, 비객체 인수 validation 등. 기존 recovery-03 이후 실제 native callback으로 전달하는 수정과 검사 재사용. 현재 모델의 잘못된 인수를 자동 보정하지 않는다. |
| Ollama parser | `###TRANSFER###` 파싱 HTTP 500. 기존 로컬 parser 복구 빌드를 재사용한다. 모델 가중치 변경이 아니며 공식 배포 Ollama 바이너리와는 구분한다. |
| 빈 모델 출력 | 공식 simulator가 content/tool_calls 없는 응답을 거절. 과거 2건은 MODEL 표기지만 공식 score=null이므로 유효한 공식 0점 표본에 포함하지 않는다. |
| SWE 환경 | 4건 디스크/Commit 보호, 2건 Windows `resource` import 실패. 기존 Linux Docker evaluator 경계를 재사용한다. |
| SWE 실제 모델 실패 | 공식 완료 후 무패치/테스트 실패 9건. 실행 실패와 섞지 않으며 모델 정답을 만들기 위한 보완은 하지 않는다. |
| 평가 로그 손실 | 기존 공통 worker와 SWE Linux worker 경계에서 stdout/stderr를 원본 파일로 저장하지 않았다. 이번에 성공·비정상 종료 모두 반환된 출력을 저장한다. 프로세스 강제 timeout 이전 부분 출력의 완전 보존까지 보증하지 않는다. |

기본 profile의 `max_seconds=600`만 보면 SWE 평가기 예약 600초와 충돌하지만 실제 runner가 SWE 1,800초, τ² 900초로 설정한다. 실행 경로를 확인한 뒤 결함 가설을 철회했으며 시간 예산은 변경하지 않았다.

## Orchestration 및 호환성

초기 조사 뒤 같은 작업 트리에서 Model-driven Phase 02/03가 진행됐다. 첫 실행 중 23개 런타임 소스 변경을 `source-drift.json`에 기록했다. 초기 결과는 원본 진단 자료로 보존하며, 새 구현의 고정 조건 결과와 섞지 않는다. 사용자의 대기 요청에 따라 추가 추론을 멈췄고 Phase 03 완료 통보 후 재개했다.

`../wave19-model-driven/05_COMPLETION_AND_EVIDENCE_REPORT.md`에 따르면 Phase 03는 구조화된 완료 보고 및 Host 실행 증거 검증을 구현했지만 설치본 배포·실제 모델 검사는 미수행이었다. 이번 재개에서 정상 설치기를 통해 vendor Core를 새 슬롯 `iris-agent.slot-891c17b9e91249e3`에 설치했고, 실제 GPT-OSS 응답 검사 후 활성화했다. 이전 슬롯은 복구 슬롯으로 보존했다. 설치 manifest 일치, 새로운 Sidecar 프로세스의 시작, 관련 80개 검사를 확인했다. 사용자 GUI의 기존 프로세스 전체를 재시작했다는 의미는 아니다. 벤치마크는 새 설치 Core와 저장소 Sidecar를 새 worker로 사용한다.

완료/도구 동작의 실행 조건이 변경됐으므로 동일한 고정 6개 ID를 `wave19-revalidation-phase01-03`에서 다시 측정한다. 동결 소스 SHA256은 `63a06b5272082b501cb2aea06799c0c4ee51174cfc5de9958428e9b5ea306e95`이다. 구현 자체나 모델의 오답은 이번 작업에서 수정하지 않는다. 기존 native grant·스키마·context·artifact 경계와 독립 workspace/session을 유지한다. benchmark 압축 정책은 off다.

## 이번 실행에서 발견한 측정 결함과 수정

- Native 응답 대기의 `queue.Empty`가 빈 오류 문자열을 만들고, runner의 truthiness 검사 때문에 오류가 MODEL로 잘못 분류됐다. 대기 만료를 명시적 `TimeoutError`로 바꾸고 오류 key 존재 여부로 실패를 판별한다. 공식 점수는 null로 남긴다.
- SWE는 모델 호출/시간/도구 오류 한도에 도달하면 이미 캡처한 실제 diff가 있어도 공식 채점을 건너뛰었다. diff 추출 성공을 확인한 이 세 종류의 제어된 종료만 동일 patch로 채점하고 `generation_error`를 보존한다. 시스템/환경 오류나 diff 추출 실패는 채점하지 않는다. 빈 patch도 공식 규칙으로 평가한다.
- 공식 worker 및 Linux evaluator가 반환한 stdout/stderr를 성공/실패 모두 보존한다.

각 결함의 실패 회귀를 먼저 재현했고 직접 관련 검사 35개가 통과했다. 첫 실행 SWE 3개의 보존된 빈 patch는 추가 추론 없이 별도 공식 평가로 모두 resolved=false였다. 이 복구 채점은 원본 생성 조건의 소스 변동을 해소하지 않으므로 새 실행을 대체하지 않는다.

## 근거

- `.tmp/iris-benchmark/revalidation-phase01/historical-items.json`: 74개 원본 경로, 상태, 실제 누적 입력/생성량, 당시 context/generation 상한.
- `../wave19/recovery-02/README.md`, `../wave19/recovery-03/README.md`, `../wave19/recovery-05/README.md`: 기존 복구의 범위와 한계.
- `../wave19-hotfix/phase-03/failure-attribution.md`: 이후 120 NOT_RUN을 실패 0점으로 만들지 않는 기존 원칙.
- `.tmp/iris-benchmark/revalidation-phase01/source-identity.json`: 현재 소스 해시 및 기존 변경 포함 작업 트리 식별.
- `.tmp/iris-benchmark/revalidation-phase01/stage02-red.*`, `stage02-green.*`: 실패 우선 검사 및 39 passed.
