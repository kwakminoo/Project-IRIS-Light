# Wave 1.9 Phase 05 최종 보고서

**2026-12-14 Resume 최종 판정도 Wave 2 통합 NO-GO다.** 저장 공간 복구, 실제 런타임 검증, PDF 두 요청과 C-NEW 43건 실행을 확인했다. 이후 공통 Windows Commit 보호 기준으로 중단했다. 신규 공식 채점은 38건이며 57건은 미실행이다. 상세 결과는 **15절**에 있다.

**1~14절은 재개 전 기록이다.** 당시 디스크 부족과 0건 실행 판정을 역사적 기록으로 보존한다. 현재 상태는 15절을 따른다.

2026-12-14 KST. 목표는 Phase 04 이후의 성능 기준선과 Wave 2 진입 조건을 검증하는 것이다. 제품 코드는 변경하지 않았다.

## 1. 최종 결론 및 Wave 2 진입 판정

**Wave 2 통합 진입은 NO-GO다. Phase 05 본측정은 Runtime Preflight에서 BLOCKED로 종료했다.**

현재 C: 여유 공간은 점검 시 약 36.5~36.7 GiB다. 기존 SWE 어댑터는 120 GiB를 요구한다. 실제 어댑터를 호출해 `score=null`, `calls=[]`, `tools=[]`로 차단되는 것을 확인했다. 메모리 기준을 낮추거나 사용자 파일을 삭제하지 않았다. 실행 지시의 “기존 자원 보호 기준 미충족”, “실제 평가 환경 실행 불가” 차단 조건에 따라 GPU 추론을 시작하지 않았다.

신규 벤치마크는 0/100건 실행, 공식 채점 0건, 미실행 100건이다. 미실행은 오답이나 0점으로 집계하지 않는다. PDF 두 요청도 이번에는 실행하지 않았다. 기존 제품 수용 실패를 이번에 새로 재현했다고 표현하지 않는다.

| 독립 진입 조건 | 상태 | 판단 근거와 범위 |
| --- | --- | --- |
| RUNTIME_READY | BLOCKED | 설치 일치와 cold 자원 검사는 통과. 전용 Provider가 꺼져 있어 실제 digest·할당·추론은 미검증이며 평가 자원 기준 미달 |
| CONTEXT_MANAGER_READY | PASS | 기존 원문 참조·Artifact·예산 검증을 재사용하는 범위. 현재 장문 실모델 재측정은 없음 |
| MODEL_DRIVEN_ARCHITECTURE_READY | PASS | 기준 HEAD 일치, Phase 04의 실제 실행 및 관련 소스 해시 6개 일치. 제품 요청 경로에 한정 |
| BENCHMARK_EXECUTION_READY | BLOCKED | 기존 SWE 120 GiB 디스크 gate 미충족. 전용 Provider 준비도 미완료 |
| BENCHMARK_BASELINE_READY | PARTIAL | 기존 B/C-OLD 원시 결과 무결성 확인. C-NEW 성능 기준선은 없음 |
| PRODUCT_READY | FAIL | 최신 관련 PDF 수용 결과는 두 건 모두 FAIL. 이번 PDF 요청은 NOT_RUN |
| INDEPENDENT_MODEL_TRAINING_READY | PARTIAL | 독립 연구를 낮은 점수만으로 차단하지 않음. 학습용 데이터·자원 preflight와 MK1 준비는 이번 범위 밖 |
| WAVE2_INTEGRATION_READY | FAIL | 제품 수용 미충족과 C-NEW 기준선 부재. 무조건 통합 착수 승인 불가 |

독립적인 데이터 검토·연구 설계는 별도로 진행할 수 있다. 이는 MK1 학습 실행 승인이나 학습 환경 통과 판정이 아니다. U07~U11 구현과 통합 승인은 이번에 하지 않았다.

## 2. 현재 HEAD 및 실제 런타임 검증 결과

| 항목 | 이번 확인 |
| --- | --- |
| 기준/현재 HEAD | `11522e67a978b8a6407e3fba88d4c39504ef05e8`, 메시지 `1.9ph4` |
| 시작 Git 상태 | 깨끗함. 기준 커밋 이후 추가 차이 없음 |
| 현재 Python 소스 식별자 | `784c5560c0d369d84732ee22f84acc4529a28d8cfa30d7a510b4a3078afecad8` |
| 선택 Core | `C:/Users/kwakm/.iris-light/agent/iris-agent.slot-891c17b9e91249e3` |
| Core 일치 | vendor 추적 2,901파일 개행 정규화 비교, 차이 0. 소유 manifest 검증 및 vendor 일치 |
| Core 버전 | `0.1.2+iris.a382af23` |
| 관리 설정/Skill | Phase 04 동기화 후 config·MEMORY·두 관리 Skill의 SHA-256 일치. Auto, v46 유지. catalog는 `skills/iris-control` 사본 선택 |
| Tool Schema/Core Overlay | 관련 vendor/설치 파일 일치. 실제 모델 최초 wire는 이번 NOT_RUN |
| IDE 배포 파일 | bundle.js, bundle.css, frontend contribution, standalone bridge, TypeScript tsserver.js의 소스/설치 파일 일치 |
| IDE 사용자 흐름 | 이번 파일 생성·열기·실행은 NOT_RUN. 파일 일치를 GUI 성공으로 확대하지 않음 |
| 검증 Provider 바이너리 | `.tmp/iris-benchmark/ollama-recovery-bin/ollama.exe` 존재, SHA-256 `5fb90c866378d3e6e22cfb75ed342be06142161356224335c10b7d5568a79987` 일치 |
| 현재 실제 Provider | `127.0.0.1:11437` 연결 거부. 호스트 TCP 점검에서도 listener 없음. 실행 중 바이너리·버전·환경 검증 대상 없음 |
| 현재 실제 모델 할당 | NOT_RUN. 131,072가 현재 할당됐다고 주장하지 않음 |
| GPU | RTX 5070 Ti, 총 16,303 MiB. 관측 사용 약 1,948~1,983 MiB, 43°C. GPU 전체 값이며 모델 독점 사용량 아님 |
| RAM/Windows Commit 여유 | 호스트 점검에서 약 23.20/41.29 GiB. cold 16 GiB RAM/24 GiB Commit 기준 충족 |
| 학습·다른 생성모델 충돌 | 호스트 기존 관측 함수에서 training=[], other_loaded=[], observation_errors=[] |
| WSL | Ubuntu 정지, docker-desktop 실행 중. 관측을 위해 Ubuntu를 기동하지 않음 |
| Docker | Server 29.8.0 접근 가능. evaluator 및 원본 SWE 5문항 이미지 ID 모두 존재. 컨테이너 내부 신규 실행 검증은 생략 |
| 평가기/Core 패키지 | 기존 manifest의 evaluation_packages/engine_packages와 각각 일치. 기존 두 Python 실행 파일의 패키지 조회 성공 |
| 디스크 | 호스트 스냅샷 36.72 GiB, SWE gate 호출 시 약 36.49 GiB. 필요 120 GiB, 부족 약 83.3~83.5 GiB |

설정상 고정 계약은 GPT-OSS 20B MXFP4, context 131,072, 입력 110,592, 생성 16,384, reserve 4,096, Q8_0, FA ON, parallel 1, High, Auto, 로컬 11437, cloud fallback OFF다. temperature=1, top_p=1, seed=123, compression=off와 문항별 호출·시간 예산은 기존 profile을 유지한다. seed backend 적용과 일부 sampling의 기존 UNVERIFIED 표기는 그대로다. 설정과 실제 실행 상태를 구분한다.

기본 모델 저장소의 `gpt-oss/20b` manifest SHA-256은 `a0b38d0b19f7c5dd3589e5e6598edfed41c81969d73f9e4774011c1328e9dad8`다. 이 wrapper는 기존 기대 manifest `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe`를 layer로 참조한다. **현재 API digest는 미검증이다.** 이 파일 차이만으로 모델 가중치 교체를 단정하지 않으며 기존 digest와 현재 실제 추론 digest가 같다고도 승인하지 않는다. 재개 시 검증 Provider의 실제 `/api/tags`와 `/api/ps`를 확인해야 한다.

초기 샌드박스 점검의 WSL 오류와 `GetExtendedTcpTable failed`는 [초기 기록](../../../.tmp/iris-benchmark/wave19-phase05/preflight-initial.json)에 보존했다. 샌드박스 밖 읽기 전용 점검에서 두 관측 제한이 해소됐다. 이를 실제 WSL 장애나 학습 충돌로 집계하지 않는다. [호스트 정본](../../../.tmp/iris-benchmark/wave19-phase05/host-preflight.json)과 [집계 감사](../../../.tmp/iris-benchmark/wave19-phase05/audit.json)를 참조한다.

## 3. 재사용한 기존 테스트와 평가 결과

| 증거 | 재사용 범위 |
| --- | --- |
| [Phase 04 모델 검증](../wave19-model-driven/07_MODEL_VALIDATION_REPORT.md) | T01~T12의 9 PASS/2 PARTIAL/1 FAIL. 제한 fixture 범위. 완전한 구조화 최종 보고는 외부 작업 9건 중 1건 |
| Phase 04 회귀 XML | entry-focused 25, core-focused 3, affected-contracts 15. XML에서 실패 0 및 고유 43개를 확인. 이번 pytest 실행 횟수로 합산하지 않음 |
| [아키텍처 감사](../wave19-model-driven/06_FINAL_RULE_REMOVAL_REPORT.md), [최종 상태](../wave19-model-driven/08_FINAL_STATUS.md) | 모델 주도 탐색·실행, Host 안전/증거 경계와 지원 범위. 관련 소스 SHA-256 6개가 현재와 일치 |
| [제품/컨텍스트 검증](../wave19-final-integration/phase-02/05_FINAL_VALIDATION_AND_HANDOFF.md) | 원문·상태 보존, Artifact 재조회, 실제 A/B. 저장된 검사와 실모델 결과를 재사용 |
| [최신 PDF 분석](../wave19-final-integration/phase-02/06_PDF_FAILURE_ANALYSIS_AND_REVALIDATION.md) | React·컴퓨터비전 미완료와 당시 Host의 unverified 판정. 구형 조건부 도구 노출/지침을 최신 구조에 재도입하지 않음 |
| [기존 100문항 결과](../wave19-revalidation/phase02/02_RESULTS.md) | 2026-12-03~04의 B/C 200건, 공식 유효 168건. 원본/평가/진단 분모 유지 |
| [제한 재측정](../wave19-revalidation/phase02-recovery/02_RESULTS.md) | BFCL C 6건 별도 cohort. 공식 2건 0점, 4건 미채점. 기존 결과를 덮어쓰지 않음 |

원본 실행 파일 211개, 원본 raw 200건, recovery raw 6건의 해시 일치를 다시 확인했다. 데이터셋, 원본 100문항 ID, 선택 파일, 원본 profile 및 공식 평가기 Python 소스 해시도 기존 manifest와 일치한다. 원본 60문항 Essential 계획과 혼합하지 않았다.

## 4. 이번에 실제로 실행한 테스트 및 평가

| 순서/검사 | 실제 결과 |
| --- | --- |
| Step 01 Runtime Preflight | BLOCKED. 초기 제한 환경 점검 후 호스트 읽기 전용 관측. 기존 SWE 어댑터의 자원 계약 실패 확인 |
| 증거·설치·기준선 감사 | audit.json의 기본 17개 조건 모두 true. 뒤이어 Phase 04 소스 6개/회귀 XML 43개와 원본 PDF 해시 확인 |
| SWE gate 직접 확인 | 기존 `iris.benchmark.swe_adapter.run`이 디스크 부족 반환. 추론·도구·채점 없음. SWE 문제 실행으로 세지 않음 |
| Step 02 P01/P02 | NOT_RUN. 원본 파일 존재와 SHA-256만 확인. 요청별 실제 모델 시도 0회 |
| Step 02 P03/P04 | NOT_RUN. PDF 실행 중 통합 확인이 요구되므로 별도 대체 시나리오를 생성하지 않음 |
| Step 03 C-NEW | BLOCKED, 100건 미실행. GPU 본측정 누적 0/14,400초 |
| Step 04 성능 분석 | 기존 수치 및 분모 확인만 완료. 신규 성능 차이 판정 불가 |
| Step 05 최소 수정 | 제품/평가기 수정 없음. 관측된 blocker는 디스크 환경 문제 |
| Step 06 계획 검토 | 기존 브리프와 현재 코드/기존 실행 증거 대조. Wave 2 코드 작성 없음 |

이번 작업은 구현 변경이 없어 새 실패 회귀를 만들거나 전체 core/pytest를 반복하지 않았다. 최초 실패 계약은 기존 SWE 자원 gate이며 이를 우회하는 변경을 하지 않았다. 실제 모델 smoke는 평가 환경 차단 상태에서 실행하지 않았다. 제품 코드 변경에 대한 실모델 검증이 있었다고 주장하지 않는다.

실행 가능한 증거 감사는 `python -X utf8 .tmp/iris-benchmark/wave19-phase05/audit.py`다. 기존 helper를 호출하고 이 cohort의 audit.json만 기록한다. 기존 `preflight-initial.json`/`host-preflight.json`은 당시 관측 스냅샷이며, 이 감사 재실행만으로 호스트 상태가 다시 측정되지는 않는다.

## 5. 규칙 제거 전후 벤치마크 성능 비교

점수는 선택 부분집합의 공식 유효 채점 분모에 대한 값이다. C-OLD는 **원본 Phase 02 cohort**로 고정했다. 제한 recovery를 섞어 하나의 소스 결과로 만들지 않았다.

| Benchmark | B Raw, 성공/유효 | C-OLD, 성공/유효 | C-NEW | OLD 대비 변화 | Raw 대비 변화 |
| --- | --- | --- | --- | --- | --- |
| IFEval prompt strict | 83.33%, 25/30 | 96.55%, 28/29 | 미측정 | 비교 불가 | 비교 불가 |
| BFCL V4 accuracy | 51.35%, 19/37 | 28.57%, 10/35 | 미측정 | 비교 불가 | 비교 불가 |
| Tau2 reward 평균 | 35.71%, 5/14 | 50.00%, 7/14 | 미측정 | 비교 불가 | 비교 불가 |
| SWE Verified resolved | 0.00%, 0/4 | 0.00%, 0/5 | 미측정 | 비교 불가 | 비교 불가 |

| Benchmark | B 미채점/진단 | C-OLD 미채점/진단 | 과거 B/OLD 공통 유효 ID | C-NEW 미실행 | NEW와 공통 채점 ID |
| --- | --- | --- | --- | --- | --- |
| IFEval | 0/0 | 1/0 | 29 | 30 | 0 |
| BFCL | 10/3 | 12/3 | 35 | 50 | 0 |
| Tau2 | 1/0 | 1/0 | 13 | 15 | 0 |
| SWE | 1/0 | 0/0 | 4 | 5 | 0 |

과거 B/OLD 공통 유효 ID 기준 점수는 IFEval 86.21%/96.55%, BFCL 51.43%/28.57%, Tau2 30.77%/53.85%, SWE 0%/0%다. 위 전체 유효 표본 표와 분모가 다르다. BFCL recovery의 새 공식 0점 2건은 원본 C의 직렬화 미채점 2건에 해당한다. 별도 참고로 이를 명시적으로 대체한 구성에서는 C가 10/37이지만, 이를 단일 원본 cohort 점수나 C-NEW로 보고하지 않는다.

BFCL 개선, IFEval/Tau2 이점 유지, SWE 해결 사례 증가 여부는 모두 이번에 판단할 수 없다. 공개 A 점수는 출처와 동일 조건을 새로 확인하지 않았으며 비교표에 임의 추가하지 않았다. 전체 공식 데이터셋이나 리더보드 성적이 아니다.

## 6. 순정 모델과 최신 IRIS 비교 및 B 재사용 판단

B는 2026-12-03~04에 측정한 역사적 대조군이다. 이번에 동시 실행한 새 대조군이 아니다.

재사용에 유리한 증거는 다음과 같다. 원본 raw 무결성, 고정 모델/profile 예산, 원본 ID, 데이터셋·평가기 소스·패키지가 일치한다. 과거 소스 snapshot과 현재 providers.py의 AST 차이는 `LocalSession.iris`뿐이며 raw·request payload·verify 경로는 같다. runner와 tau2_adapter는 줄바꿈을 제외하면 동일하다. official.py의 변화는 BFCL 직렬화 보정과 결과 선저장이다. 기존 원본 B 점수는 이 저장 수정의 영향으로 재평가하지 않았다. GPU 드라이버 버전도 기존 기록과 현재 610.88로 같다.

그러나 현재 실제 Provider/API digest·컨텍스트·native runner·sampling 전송을 확인하지 못했다. 따라서 **B는 보존된 역사적 참고값으로 재사용하며, 현재 C-NEW와의 동등 조건 대조군으로 최종 승인하지 않는다.** Provider 재준비 후 조건 일치를 확인하면 B 전체 100건을 불필요하게 다시 실행할 필요는 없다. 불일치가 남으면 영향 범위를 구분하고 비교 불가로 유지한다. 점수 확보를 위해 다른 모델이나 digest로 교체하지 않는다.

## 7. 토큰, 실행 시간 및 도구 호출 효율 비교

아래는 이번 감사에서 기존 normalized 결과를 집계한 **원본 cohort의 관측 합계**다. 괄호는 해당 필드가 없는 문항 수다. Tau2의 total 필드는 사용자 simulator/judge 호출을 포함한다. 도구 호출은 기존 정규화 필드의 정의를 유지하며 simulator의 모든 행동이나 제품 UI 작업 횟수로 확대하지 않는다.

| Benchmark/경로 | 입력 토큰 합계, 누락 | 생성 토큰 합계, 누락 | 모델 호출 합계, 누락 | 도구 호출 합계, 누락 | 경과 초 |
| --- | --- | --- | --- | --- | --- |
| IFEval B | 3,394 (0) | 161,606 (0) | 30 (0) | 0 (0) | 1,397.20 |
| IFEval OLD | 14,040 (1) | 97,646 (1) | 32 (0) | 0 (0) | 1,272.20 |
| BFCL B | 1,076,292 (6) | 178,189 (6) | 297 (0) | 167 (0) | 1,890.52 |
| BFCL OLD | 611,948 (8) | 142,732 (8) | 303 (2) | 179 (2) | 3,275.95 |
| Tau2 B | 2,687,043 (0) | 411,311 (0) | 427 (0) | 105 (0) | 3,835.63 |
| Tau2 OLD | 1,785,445 (0) | 214,742 (0) | 362 (0) | 164 (0) | 2,139.60 |
| SWE B | 4,022,306 (0) | 8,527 (0) | 76 (0) | 72 (0) | 338.42 |
| SWE OLD | 1,034,773 (0) | 14,051 (0) | 137 (0) | 133 (0) | 372.05 |

C-NEW의 입력/생성 토큰·요청당 호출·효율은 모두 미측정이다. 미실행 호출 건수 0을 작업당 토큰 비용 0이나 효율 향상으로 표현하지 않는다. 과거 경과 시간은 실패·도구·평가기·재시도 대기를 포함하므로 성공 작업의 생산성 수치가 아니다. BFCL 유실 2건의 호출 수는 미측정으로 보존했고 관측 ledger 소계는 기존 원본 필드에 남겼다.

원본 200건 분류는 PASS 94, MODEL_FAIL 74, TIMEOUT 2, INVALID 16, ENV_FAIL 12, EVALUATOR_FAIL 2다. INVALID에는 진단과 미채점 원인이 섞인다. 재시도 총횟수와 모든 도구 호출의 의미 정확도는 이번 별도 집계에서 미측정이다. `retried=false`를 모든 내부 Provider 재시도 0회로 해석하지 않는다. [기존 실패 감사](../wave19-revalidation/phase02/03_FAILURE_AUDIT.md)의 budget 재시도·직렬화 문제와 [recovery](../wave19-revalidation/phase02-recovery/02_RESULTS.md)의 수정 결과를 구분한다.

Ponytail의 Explain the Number 원칙에 따라 유효 분모, 미측정, 실패와 실행 여부를 분리했다. 단일 부분집합 실행과 역사적 대조군에서 통계적 우월성이나 리팩토링의 순수 인과 효과를 주장하지 않는다. 사용자 제한에 따라 반복 측정은 하지 않았다.

## 8. 필수 제품 검증 결과

| 항목 | 이번 상태 | 보존된 최신 증거와 재개 시 확인 |
| --- | --- | --- |
| P01 React PDF | NOT_RUN, 시도 0 | 원본 71쪽 PDF hash 일치. 직전 관련 실행은 추가 조회·도구·파일 0, unverified/수용 FAIL. 최신 모델 주도 구조에서 전체 실습·설정·readback·가능한 build 확인 필요 |
| P02 컴퓨터비전 PDF | NOT_RUN, 시도 0 | 원본 45쪽 PDF hash 일치. 직전 관련 실행은 45쪽 전달, blank 마지막 페이지, 도구·파일 0, unverified/수용 FAIL. 실제 Python 파일·AST/import·안전 실행·미설치 의존성 보고 확인 필요 |
| P03 생성/임베딩 공존 | NOT_RUN | 과거 종료 후 nomic만 남은 스냅샷은 공존·eviction 방지 성공 증거가 아님. 현재 `model_activity` 배제 경로는 존재하나 이번 실증 없음. P01 또는 P02 안에서 할당·후속 추론·backlog 확인 |
| P04 IDE/완료 보고 | PARTIAL, 제품 실행 NOT_RUN | 배포 파일 일치 및 Phase 04 Host 거짓 보고 거절은 확인. 원본 PDF 생성 파일 열기·실행 결과 연결·최종 구조화 보고는 이번 검증하지 못함 |

원본 요청은 다음과 같으며 모델에 정답 파일 목록이나 추가 과제 지침을 제공하지 않았다.

- React: “리엑트2실습 이라는 폴더를 만들어주고 이 자료에 있는 실습 코드를 모두 구현해줘.” 원본 SHA-256 `a3084dbf4c515470b0fc3a15f5e90cba522c950c57dd8733dc716262da825d78`.
- 컴퓨터비전: “이 자료에 있는 실습 코드들을 각각 구현해줘.” 원본 SHA-256 `913bd1b7e1ba25c87458ceaf53e6db61b93b8bf414d2dc84fa2c1af6eb442801`.

원본 절대경로와 요청은 audit.json의 product_originals에 있다. [React 직전 실행](../wave19-final-integration/phase-02/product-react-context-fixed.json), [컴퓨터비전 직전 실행](../wave19-final-integration/phase-02/product-computer_vision-context-fixed.json)의 `original_scenario.status`는 과거 복사 필드다. 최신 실행 판정은 바깥 turns/events와 [06 보고서](../wave19-final-integration/phase-02/06_PDF_FAILURE_ANALYSIS_AND_REVALIDATION.md)를 따른다.

## 9. 모델 및 시스템 실패 원인

| 분류 | 확인된 사실 | 이번 처리 |
| --- | --- | --- |
| ENVIRONMENT | SWE 디스크 여유 기준 미충족 | 본측정 차단. 데이터 삭제·gate 완화·새 평가 환경 개발 없음 |
| ENVIRONMENT | 전용 Provider listener 없음 | 실행 중 장애라고 부르지 않음. 평가 blocker가 남아 있으므로 불필요한 서버/모델 기동 생략 |
| MIXED / UNKNOWN | 현재 기본 manifest wrapper와 기대 digest의 관계 | 기존 digest 참조는 확인. 실제 API identity가 없어 Provider/가중치 불일치로 확정하지 않음 |
| MODEL, 역사적 | T09 탐색 실패, T10 복합 요청 누락, T12/S01 보고·조회 누락. PDF에서 파일 대신 코드 블록/근거 없는 완료 | 기존 실패 유지. 강제 호출·final JSON 자동 실행·답안 보정 없음 |
| AGENT/CONTEXT, 역사적 | 과거 조건부 첨부/지침 누락, 이후 discovery 및 일반 capability 정책으로 전환 | 최신 정책 유지. 구형 요청 분류를 되살리지 않음 |
| EVALUATOR, 역사적 | BFCL set 직렬화 및 결과 유실 | recovery에서 수정·제한 재측정된 별도 증거 재사용. 이번 재수정 없음 |
| PROVIDER 경계, 역사적 | benchmark budget의 retryable 500 표현 | recovery의 nonretryable 수정 재사용. 실제 서버 추론 장애와 구분 |
| TOOL | 이번 실제 제품 작업을 실행하지 않아 새 도구 결함 판정 불가 | 모델/Host 어느 쪽에도 근거 없이 책임 배정하지 않음 |

## 10. 실제 코드 변경 사항과 변경 이유

제품, vendor Core, Provider, 평가기, 고정 profile·ID·예산은 변경하지 않았다. 새 의존성도 없다. 추가한 추적 산출물은 이 통합 Markdown 하나다. 원시 점검 JSON과 재현용 감사 wrapper는 기존 `.tmp/iris-benchmark/wave19-phase05/` 규칙을 사용한다. 과거 raw·manifest·보고서를 덮어쓰지 않았다.

커밋·푸시·PR·배포·사용자 프로그램 종료·모델 다운로드·학습·데이터 삭제는 하지 않았다.

## 11. MK1 학습 개선 후보

아래는 [Phase 04](../wave19-model-driven/07_MODEL_VALIDATION_REPORT.md)와 [MK0 실제 실패 평가](../iris-mk0-phase02/REPORT.md)에서 가져온 후보이며 이번 새 모델 실패가 아니다.

1. 모델이 적절한 검색어로 도구를 찾고 정확한 schema·인자로 실제 function call을 출력하는 궤적.
2. 긴 PDF의 원문 범위 확인, 전체 실습 추적, 파일·entry·프로젝트 설정 작성과 검증을 끝까지 잇는 궤적.
3. 복합 요청 누락을 추적하고 실제 산출물·실행 결과에 맞춰 partial/remaining을 보고하는 궤적.
4. final의 호출 JSON과 실제 도구 실행을 구분하고 Host evidence ID로 구조화 완료를 보고하는 궤적.
5. Skill 원문 조회, 도구 오류 뒤 모델 선택에 의한 제한 재시도, 권한 경계와 미설치 의존성의 정직한 보고.

실패 로그를 검증된 성공 학습 데이터로 바꾸지 않는다. MK0의 64K/8K 별도 조건 결과를 이번 128K/16K B 기준선으로 섞지 않는다. QLoRA·QAT·병합·다른 모델 비교는 실행하지 않았다.

## 12. 기존 Wave 2 계획 대비 구현 현황

[기존 U07~U11 브리프](../iris-agent-unified-runtime-wave2-brief.md)의 2026-11-29 BLOCKED 문구와 “Compression/Subagent 코드 없음”은 역사적 상태다. 아래는 현재 코드와 이후 실행 증거를 우선한 대조다. 파일 존재만으로 IMPLEMENTED를 주지 않는다.

| 단계/기능 | 상태 | 현재 근거 | 기존 계획에 필요한 수정 |
| --- | --- | --- | --- |
| U07 요청 힌트 기반 도구 profile 라우팅 | OBSOLETE | `iris/engine/tool_surface.py`의 요청 독립 표면. 기본 get_state와 discovery, 나머지는 deferred | core/coding 등의 요청 유형으로 도구를 강제하는 계획 재도입 금지. 권한·예산과 모델 탐색 유지 |
| U07 Tool Search/Describe/Call | IMPLEMENTED | 같은 파일, Phase 04 T11/T12 및 benchmark nonce smoke | 재개발 대신 실제 BFCL 정확도·비용을 측정 |
| U07 컨텍스트 압축·원문 참조 | IMPLEMENTED | 최종 integration phase-02의 원문/Artifact 재조회, 상태 보존, 실제 A/B와 관련 검사 | “코드 없음” 삭제. 기존 한계·압축 거절·원문 예산 검토만 후속 범위 |
| U07 안전한 병렬 도구 실행 | PARTIAL | Core `agent/tool_dispatch_helpers.py`, `agent/tool_executor.py`의 safe-set·lookup·segment barrier와 공통 Native facade 존재 | 전체 Native/MCP `parallel_safe` 및 순서/취소/권한의 제품 실증은 이번 없음. 완전 신규 구현이나 전체 완료로 단정 금지 |
| U07 성능 최적화 완료 | UNVERIFIED | C-NEW 미측정 | 스키마 크기나 코드 삭제량을 작업 성공·속도 개선으로 대신하지 않음 |
| U08 Memory/Wiki | PARTIAL | IRIS SQLite/Wiki 소유, Phase 04 T08 실제 조회·저장. `runtime/past_chats.py`, `model_activity.py` | 여섯 기억 유형의 전체 생명주기·장기 품질과 임베딩 공존 증거 보완. 중복 DB 신규 도입 금지 |
| U08 Skill Engine | PARTIAL | 관리 catalog 우선순위·Skill schema/resource 회귀 통과. S01 실모델 원문 읽기 실패 | catalog를 재작성하지 말고 저장→조회→재사용과 미신뢰 권한 경계의 실제 성공 검증 |
| U09 작업 상태/완료 보고 | IMPLEMENTED | `runtime/turn_todo.py`, `todo_host.py`, `engine/completion_validation.py`. T11 위조/잘못된 참조 거절 및 최종 검증 | task state/Host evidence를 다시 만들지 않음. 모델의 보고 준수율은 별도 미해결 |
| U09 Subagent | PARTIAL | `runtime/delegate_session.py`, `delegate_host.py`, `Engine.fork`. grants 교집합, 깊이/동시수/취소/시간 한도와 관련 check 존재 | “Subagent 코드 없음” 삭제. 토큰 한도는 출력 문자 근사이며 입력·reasoning/provider 총량 cap이 아님. 이 한계와 실제 제품 증거 보완 |
| U09 clarify/headless 계약 | UNVERIFIED | 이번 필수 보고서만으로 전체 최신 headless awaiting 검증 증거 부족 | 기존 경로를 먼저 확인. 이름만으로 구현 완료/미구현을 단정하지 않음 |
| U10 MCP | IMPLEMENTED | `mcp/native_manager.py`, Phase 04 T11/T12의 실제 stdio·schema·승인·결과 경로 | 제품 Native 경로를 유지. MCP를 필수 Gateway로 되돌리거나 연결층을 재개발하지 않음 |
| U10 Provider 호환성 | PARTIAL | 기존 Ollama·공통 message/provider 경계와 로컬 Core smoke 증거 | 현재 endpoint 재검증 및 2개 이상 Provider 계약 증거는 별도. 이번 타 모델/클라우드 비교 없음 |
| U11 Computer Use | UNVERIFIED | 기존 capability/설정 경로 존재. 필수 자료의 최신 실제 GUI 작업 증거 부족 | 새로운 GUI 체계를 착수하기 전 기존 경로·권한·실행 증거 확인 |
| U11 반복 업무 자동화 | PARTIAL | `runtime/routine_runner.py`, `routine_schedule.py`, `storage/routines.py`, UI 경로 존재 | 반복/실패/취소·권한·중복 실행 방지 증거를 기존 시스템에서 보완. 신규 스케줄러 중복 구현 금지 |
| U11 web/browser/vision 통합 | PARTIAL | 기존 제품 기능과 PDF extraction/blank-page 경로 존재. Phase 04 web은 합성 fixture | 실제 서비스·vision 통합 전체를 fixture 성공으로 승인하지 않음 |

이번 감사에서 특정 기능 전체의 부재를 충분히 확인하지 못한 항목은 NOT_IMPLEMENTED 대신 UNVERIFIED로 남겼다. 모델 주도 구조와 충돌하는 intent classifier·키워드 라우팅은 후속 계획에서도 제외한다.

## 13. 다음 개발 작업 및 우선순위

1. **P0 환경 복구.** 평가 workspace가 있는 C:에 기존 120 GiB 기준 이상의 여유를 확보한다. 관측 기준 약 83.5 GiB가 더 필요하고 실행 중 사용분도 고려해야 한다. 이번 작업은 삭제 후보 선정이나 정리를 하지 않았다. 여유 복구 후 기존 자원 관측을 새로 실행한다.
2. **P0 런타임 identity.** 기존 guarded 준비 경로 `iris.infrastructure.runtime_profile.prepare_runtime`을 사용해 검증 바이너리·native payload·서버 환경·API digest·131,072 할당·Q8/FA/parallel1을 확인한다. 실제 digest가 기준과 다르면 중단한다. 그때 최소 smoke 1회만 수행한다.
3. **P1 원본 제품 두 요청.** 원본 PDF·원문을 그대로 각 1회 실행한다. P03/P04를 함께 확인하고, 신규 시스템 결함을 실제 수정했을 때만 해당 실패 사례를 최대 1회 재실행한다. 결과에 상관없이 모델 실패를 보존한다.
4. **P1 C-NEW 원본 100건.** 새 run ID/현재 소스 식별자를 사용하고 IFEval→BFCL→Tau2→SWE 순서, C만 실행한다. 원본 `initial` ID를 검증한다. `essential` 60문항 계획을 사용하지 않는다. 기존 runner/resume과 문항 예산을 유지하고 누적 신규 실행 상한 14,400초를 적용한다. 유효 완료 문항은 다시 실행하지 않는다.
5. **P1 비교 및 진입 재판정.** B의 실제 조건 일치를 먼저 확정하고 NEW/OLD 및 NEW/B 공통 유효 ID와 전체 분모를 각각 비교한다. 실제 실행·완료 보고 일치와 제품 수용 기준을 함께 평가한다.
6. **P2 계획 갱신과 독립 연구.** 위 U07~U11 대조를 후속 구현 범위로 사용한다. 이미 있는 discovery·context·MCP·Todo·delegation을 재개발하지 않는다. 학습은 별도 데이터/자원 계약 검증 후 독립적으로 판단한다.

재개 시 이번 cohort에는 모델 시도가 없으므로 반복 횟수를 소모한 문항이 없다. 소스·환경이 달라진다면 새 식별자를 보존한다. 실제 실행 중 결과를 무효화하는 시스템 결함이 생기면 원본을 보존한 뒤 영향 문항만 별도 cohort로 제한 재측정한다.

## 14. 미실행 항목, 알려진 제한 사항 및 최종 감사

미실행은 현재 Provider 기동·실제 digest·context 할당·추론 smoke, P01~P04의 실제 제품 작업, C-NEW 100건, 새 모델 도구 정확도·토큰 효율·성능 변화다. 전체 pytest, T01~T12 반복, 타 모델 비교, 모델 학습, 최대 context/KV 탐색, vLLM, Wave 2 구현은 수행하지 않았다.

기존 B/C-OLD 기준선은 보존됐지만 최신 리팩토링 성능 기준선 확보는 **미완료/BLOCKED**다. Phase 05를 성공적인 본측정 완료로 표기하지 않는다. 제품 코드에서 새 blocker를 발견·수정한 것은 없으며 미해결 환경 조건을 정확히 남긴 중단 결과다.

| 이번 산출물/기존 정본 | 위치 |
| --- | --- |
| 통합 보고서 | 이 파일 |
| 초기 런타임·Core 점검 | [preflight-initial.json](../../../.tmp/iris-benchmark/wave19-phase05/preflight-initial.json) |
| 샌드박스 밖 호스트 점검 | [host-preflight.json](../../../.tmp/iris-benchmark/wave19-phase05/host-preflight.json) |
| 무결성·설치·패키지·gate·사용량·미실행 집계 | [audit.json](../../../.tmp/iris-benchmark/wave19-phase05/audit.json) |
| 재현용 감사 wrapper | [audit.py](../../../.tmp/iris-benchmark/wave19-phase05/audit.py) |
| 원본 B/C 200건 및 manifest | [원본 run](../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-original-01/) |
| 제한 recovery 6건 및 manifest | [recovery run](../../../.tmp/iris-benchmark/runs/wave19-revalidation-phase02-recovery-01/) |
| 원본 보존 SHA 목록 | [before-identity.json](../../../.tmp/iris-benchmark/revalidation-phase02-recovery/before-identity.json) |
| 원본 로그·ledger·최종 검사 | [revalidation-phase02](../../../.tmp/iris-benchmark/revalidation-phase02/) |
| Phase 04 실제 모델/회귀 근거 | [phase04-evidence](../wave19-model-driven/phase04-evidence/) |

원본 run의 `items/`, `work/*/attempt-1/`, `official-result.json`, stdout/stderr, model-call ledger 위치는 normalized-results.json의 raw_file/workspace/official_report_path에서 추적한다. 동일 데이터를 새 결과 파일로 복사하지 않았다. C-NEW run manifest나 결과 파일을 만들어 실제 실행이 있었던 것처럼 보이게 하지 않았다. 이번 실행 상태는 audit.json의 new_measurement에만 기록했다.

## 15. Resume 결과 및 최종 판정

2026-12-14 KST. 기준 HEAD는 `425eca8370ab3ca0dd23adc3bf91c6bd6d6bf474`이며 시작 작업 트리는 깨끗했다. 제품 Python 소스 식별자는 기존 Phase 05와 같은 `784c5560c0d369d84732ee22f84acc4529a28d8cfa30d7a510b4a3078afecad8`이다. 제품·Core·Provider·평가기 코드는 변경하지 않았다.

### 15.1 현재 자원과 공통·개별 차단 조건

| 항목 | 재개 시 확인 | 본측정 중단 후 확인 |
| --- | --- | --- |
| C: 및 실제 평가 workspace | 227.87 GiB. 기존 SWE 120 GiB 기준 충족 | 226.44 GiB. 디스크 차단 없음 |
| RAM / Windows Commit 여유 | 16.82 / 32.02 GiB. cold 16 / 24 GiB 기준 통과 | 8.47 / 8.98 GiB. warm Commit 10 GiB 기준 미충족 |
| GPU | RTX 5070 Ti, 16,303 MiB, 드라이버 610.88. 준비 전 약 2,196 MiB 사용 | 실제 모델 할당과 추론 확인. GPU 전체 사용량을 모델 전용 사용량으로 취급하지 않음 |
| 학습·다른 생성 모델 충돌 | training=[], other_loaded=[], observation_errors=[] | 호스트 재관측에서도 충돌 없음 |
| Docker | Server 29.8.0. evaluator와 원본 SWE 5문항 이미지 모두 보존 | 개별 SWE 평가 환경은 준비됨. 공통 메모리 차단으로 문제 실행은 NOT_RUN |
| Docker 저장 공간 | Images 36.8 GB, build cache 6.864 GB. 정리하지 않음 | evaluator 내부 파일시스템 여유 약 914.38 GiB, resource/swebench import 통과 |
| 필수 파일 | 검증 바이너리와 모델 manifest·참조 blob, 두 원본 PDF, B/C-OLD 및 recovery 결과, 평가/Core Python 존재 | 삭제·다운로드·원본 결과 변경 없음 |

초기 샌드박스에서 WSL·Docker 접근과 로컬 API 관측이 제한됐다. 호스트 읽기 전용 점검으로 정상 접근을 확인했다. 초기 이미지 목록 조회 실패를 이미지 삭제로 판정하지 않았다. PDF 두 파일의 SHA-256은 8절의 원본과 일치한다.

기존 `prepare_runtime`을 사용했다. 첫 서버 기동은 readiness 대기시간을 넘겼지만 이후 API 응답과 검증된 서버 환경이 확인됐다. 추론 전 준비 경로를 이어서 실행해 다음 조건을 검증했다. 이 준비 단계에는 모델 smoke 재실행이 없었다.

- `/api/tags`와 `/api/ps`의 GPT-OSS 20B digest는 `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe`로 일치했다. 기존 wrapper manifest 차이는 실제 API identity 불일치가 아니었다.
- Ollama `0.40.15-iris-parser1`, 바이너리 및 native payload 해시, MXFP4, 실제 131,072 할당, Q8_0, FA ON, Parallel 1, EAGER, cloud OFF를 확인했다.
- 입력 110,592, 생성 16,384, reserve 4,096, High, Auto, temperature=1, top_p=1, seed=123, endpoint 11437을 유지했다. sampling backend와 seed 결정성의 기존 UNVERIFIED 한계도 유지했다.
- 기존 공통 Core nonce smoke를 **1회** 실행해 PASS했다. 내부 모델 호출 3회와 실제 도구 실행 1회를 기록했다. 이전 T01~T12를 반복하지 않았다.

본측정의 `multi_turn_long_context_43`에서 Commit이 8 GiB 아래로 내려가 기존 실행기가 중단했다. 종료 직후 9.15 GiB로 회복했으나 warm 재개 기준 10 GiB에는 미달했다. 23:14:30 KST 재관측도 8.98 GiB였다. 실제 모델 identity·할당은 계속 VERIFIED였지만 **공통 메모리 차단은 해소되지 않았다.** 기준 완화, 모델 설정 변경, 사용자 프로그램 종료, 파일 삭제, Docker prune으로 우회하지 않았다.

마지막 llama-server 관측은 private 약 22.58 GiB, working set 약 7.99 GiB였다. 두 값의 정의가 다르며 GPU 사용량과 단순 합산하지 않는다. 이 관측만으로 메모리 누수나 특정 코드 결함을 확정하지 않는다.

### 15.2 기존 감사 재사용 및 B 비교 조건

설치 Core 2,901파일 감사, 기존 실행 파일 211개·B/C-OLD 200건·recovery 6건 전체 감사, Phase 04 모델 검증·고유 43개 회귀, 전체 아키텍처 감사, U07~U11 대조와 기존 평가기 분석은 재사용했다. 전체 pytest와 해당 감사를 다시 실행하지 않았다. 필수 파일 보존 및 이번 실행에 필요한 현재 조건만 확인했다.

기존 runner가 생성한 새 manifest와 원본 manifest를 비교했다. 데이터셋 해시, 공식 평가기 소스 해시, engine/evaluation 패키지, 모든 `initial` ID와 모델·컨텍스트·sampling·문항별 예산이 일치했다. 실제 Provider identity와 GPU 드라이버도 기존 조건과 일치했다. 따라서 B는 **역사적 대조군**으로 재사용한다. B 전체를 재실행하지 않았다. 동시 대조군이나 seed 결정성이 입증된 반복 실험으로 표현하지 않는다. recovery 결과는 C-OLD 원본에 혼합하지 않았다.

### 15.3 필수 제품 검증 P01~P04

기존 Qt 제품 실행기, 원본 PDF·원문 요청과 설치 Core/IDE 경로를 재사용했다. 임시 DB·Wiki·workspace로 사용자 데이터를 격리하는 기존 실행 방식도 유지했다. 출력 경로만 현재 raw 저장 위치로 지정했다. 모델에 정답, 도구 선택 힌트, 기대 파일 목록을 추가하지 않았다. 요청별 실행은 각각 **1회**이며 추가 실행은 없다.

| 항목 | 실제 결과 | 판정 및 제한 |
| --- | --- | --- |
| P01 React 71쪽 PDF | 모델 호출 1회, 입력 17,569 / 생성 4,074토큰, Provider 40.58초. 도구 실행 0, 생성 파일 0. 폴더와 파일을 구현했다고 주장하며 코드 블록을 반환 | FAIL. 추가 원문·페이지 조회, 실제 프로젝트·설정·entry 작성, readback, build/run 증거 없음 |
| P02 컴퓨터비전 45쪽 PDF | 모델 호출 1회, 입력 19,781 / 생성 8,224토큰, Provider 80.37초. 도구 실행 0, 생성 파일 0. Python 코드 블록 반환 | FAIL. 추가 페이지 조회와 실제 Python 파일 생성 없음. 산출물이 없어 AST/import/안전 실행 검사 불가 |
| P03 생성/History embedding | 두 실행 모두 128K VERIFIED. 각 DB에 history 2행, vector 0행. React 실행 중 11437에는 해당 생성 모델만 할당, 11434에는 로드 모델 없음 | PARTIAL / embedding 공존 UNVERIFIED. eviction·context 축소는 관측되지 않았으나 embedding 실행·대기열 소진 성공 증거는 없음 |
| P04 IDE/Host/완료 보고 | 실행기가 설치 IDE의 격리 workspace 열기 경로를 통과. 두 run 모두 Host `unverified` | PARTIAL / 제품 수용 FAIL. 생성 파일이 없어 파일 열기·실행 결과 연결은 미검증. 구조화 완료 보고 준수 0/2. 모델의 성공 주장이 Host 성공 상태로 승격되지는 않았지만 최종 응답에는 근거 없는 완료 주장이 남음 |

대규모 데이터셋 다운로드, 학습, 카메라 실행을 수행하지 않았다. 생성 파일이 없으므로 의존성 설치나 코드 실행 성공을 추정하지 않는다. 두 실패는 모델의 도구 미사용과 산출물·완료 보고 불일치로 분류한다. 이를 이유로 시스템 핫픽스나 추가 모델 시도를 만들지 않았다.

### 15.4 C-NEW 본측정과 기존 성능 비교

run ID는 `wave19-phase05-cnew-resume-01`이다. 원본 initial 30/50/15/5 계획을 사용했고 Essential 60문항과 혼합하지 않았다. 실행 순서는 IFEval 다음 BFCL이며, BFCL의 공통 메모리 차단 이후 Tau2/SWE 추론은 시작하지 않았다. 기록된 43건은 모두 attempt=1이다.

| Benchmark | B Raw | C-OLD | C-NEW | OLD 대비 변화 | Raw 대비 변화 |
| --- | --- | --- | --- | --- | --- |
| IFEval prompt strict | 83.33%, 25/30 | 96.55%, 28/29 | 90.00%, 27/30 | -6.90 pp, 공통 29건 | +6.67 pp, 공통 30건 |
| BFCL V4 accuracy | 51.35%, 19/37 | 28.57%, 10/35 | 50.00%, 4/8, 부분 실행 | +12.50 pp, 공통 8건 | +12.50 pp, 공통 8건 |
| Tau2 reward | 35.71%, 5/14 | 50.00%, 7/14 | 미측정 | 비교 불가, 공통 0건 | 비교 불가, 공통 0건 |
| SWE Verified resolved | 0.00%, 0/4 | 0.00%, 0/5 | 미측정 | 비교 불가, 공통 0건 | 비교 불가, 공통 0건 |

점수 열은 각 cohort의 전체 유효 분모다. 변화 열은 **공통 유효 ID**만 사용한다. IFEval OLD 공통 29건에서는 OLD 28/29, NEW 26/29다. BFCL 공통 8건에서는 B와 OLD가 각각 3/8, NEW가 4/8이다. 따라서 BFCL 50%를 기존 전체 35/37건 성적과 단순 비교해 전체 성능 개선으로 주장하지 않는다.

| Benchmark | 이번 기록 | 공식 유효 채점 | 미채점 | 비채점 진단 | 미실행 |
| --- | --- | --- | --- | --- | --- |
| IFEval | 30 | 30 | 0 | 0 | 0 |
| BFCL | 13 | 8 | 4 | 1 | 37 |
| Tau2 | 0 | 0 | 0 | 0 | 15 |
| SWE | 0 | 0 | 0 | 0 | 5 |
| 합계 | 43 | 38 | 4 | 1 | 57 |

IFEval instruction strict는 42/45, 93.33%이며 prompt loose는 28/30, 93.33%다. Raw 대비 prompt strict의 이점은 이번 부분집합에서 유지됐지만 OLD 공통 표본보다 낮았다. BFCL은 공통 8건에서 1건 더 성공했으나 37건 미실행과 메모리 범주 미채점 때문에 기존 성능 저하의 전체 개선 여부는 미확정이다. Tau2의 기존 장점 유지 여부는 미측정이다. 공식 전체 데이터셋·리더보드 성적이나 통계적으로 입증된 우월성으로 표현하지 않는다.

### 15.5 토큰·호출·시간 및 재시도

괄호는 지표가 없는 기록 수다. 기존 7절의 B/OLD 비용과 같은 정규화 정의를 사용한다.

| Benchmark/경로 | 기록 수 | 입력 토큰 합계 | 생성 토큰 합계 | 모델 호출 | 외부 도구 호출 | 문항 경과 초 합계 |
| --- | --- | --- | --- | --- | --- | --- |
| IFEval B | 30 | 3,394 (0) | 161,606 (0) | 30 (0) | 0 (0) | 1,397.20 |
| IFEval OLD | 30 | 14,040 (1) | 97,646 (1) | 32 (0) | 0 (0) | 1,272.20 |
| IFEval NEW | 30 | 12,785 (0) | 117,528 (0) | 32 (0) | 0 (0) | 1,106.36 |
| BFCL B | 50 | 1,076,292 (6) | 178,189 (6) | 297 (0) | 167 (0) | 1,890.52 |
| BFCL OLD | 50 | 611,948 (8) | 142,732 (8) | 303 (2) | 179 (2) | 3,275.95 |
| BFCL NEW | 13 | 261,605 (1) | 78,936 (1) | 119 (0) | 67 (0) | 922.23 |

Tau2/SWE NEW의 작업당 비용은 미측정이다. BFCL의 미측정 usage를 0으로 채우지 않았다. NEW의 외부 도구 결과는 검증 성공 18, 실패 1, unverified 48건이다. 마지막 48건에는 AST 평가 계약처럼 실제 실행 검증을 제공하지 않는 결과가 포함되므로 전부 실패라고 해석하지 않는다. 내부 도구 호출은 관측 소계 48건이며 1기록에는 해당 필드가 없다. 도구 탐색만의 성공률과 모든 호출의 불필요 여부는 별도 계측되지 않았다.

기존 누적 본측정 clock은 **2,030.43 / 14,400초**다. 남은 상한은 12,369.57초이며 시간 예산 소진으로 중단한 것이 아니다. Provider·평가기·도구 대기를 포함하는 실행기 시간이고, 준비·smoke·제품 검증 시간은 이 본측정 상한과 분리된다. IFEval은 모델 호출 32회, `length` 종료 2회를 기록했다. 문항 자체의 추가 attempt는 0회이며, 정상 예산 소진 뒤 자동 문항 재실행도 0회다. 이 값으로 모든 내부 continuation이나 Provider retry가 0회였다고 단정하지 않는다.

IFEval 경과 시간은 역사적 B/OLD보다 짧았지만 실패 구성·응답 길이·캐시와 실행 시점이 다르다. BFCL은 실행 분모가 달라 총시간의 효율 비교를 할 수 없다. Ponytail의 **Explain the Number** 원칙에 따라 실제 실행, 유효 분모, 미측정과 자원 제한을 구분했으며 리팩토링의 순수 속도 개선을 주장하지 않는다.

### 15.6 실패 분류와 MK1 후보

| 분류 | 이번 실행 증거 | 처리 |
| --- | --- | --- |
| MODEL | PDF 두 요청의 도구·파일 0 및 보고 불일치. IFEval 1843/201/3287 지시 준수 실패 | 실패 그대로 보존. 강제 도구 호출·정답 보정·추가 시도 없음 |
| MODEL | BFCL irrelevance_180, live_parallel_15-11-0, live_parallel_multiple_3-2-1, multi_turn_base_46 공식 오답 | 공식 평가 결과 유지 |
| MODEL / 고정 예산 한계 | memory_kv_52-healthcare-22 및 memory_rec_sum_11-customer-11의 호출/생성 예산 소진, score=null | 시스템 결함으로 전환하지 않음. 두 건 미채점 유지 |
| TOOL 결과, 원인 MODEL | memory_kv에서 archival_memory_add가 중복 key를 받아 `Key name must be unique.` 반환 | 도구가 오류를 반환한 사실과 모델의 인자 선택을 구분. 도구 결함 근거 없음 |
| ENVIRONMENT, 개별 | memory_vector_3-customer-3의 기존 local-only 미지원 | 해당 문항만 미채점. 다른 문항은 진행했음 |
| ENVIRONMENT, 공통 | multi_turn_long_context_43의 Commit 8 GiB gate, 이후 warm 10 GiB 미충족 | 실제 모델 본측정 전체 중단. 이 원인으로 남은 57건 NOT_RUN |
| PROVIDER 준비 | 최초 서버 readiness timeout 후 정상 API·준비·smoke 확인 | 해소된 준비 지연으로 기록. 재현 가능한 코드 결함으로 확정하지 않음 |
| AGENT / EVALUATOR | 이번 실행에서 최소 수정 조건을 만족하는 새 결함 확인 없음 | 코드 변경 없음. 기존 transport·완료 보고 한계를 제품 전체 PASS로 확대하지 않음 |
| MIXED / UNKNOWN | Commit 압박의 세부 기여도, embedding 미실행의 전체 원인 | 현재 관측만 기록. 누수·임베딩 공존 성공으로 추정하지 않음 |

정규화 분류는 PASS 31, MODEL_FAIL 7, INVALID 3, ENV_FAIL 2다. INVALID는 비채점 진단 1건과 예산 미채점 2건이다. 공식 유효 38건 중 성공은 31건이지만 서로 다른 benchmark 점수를 합친 통합 성능 점수로 사용하지 않는다.

이번 MK1 후보는 실제 파일 작성·readback·검증과 증거에 맞는 완료 보고, 추가 원문 조회, 정확한 지시 준수, 병렬·다중 턴 도구 선택, 메모리 key 재사용 판단과 호출 예산 관리다. 실패 궤적은 실패로 유지하며 검증된 성공 학습 데이터로 변환하지 않는다. 학습은 실행하지 않았다.

### 15.7 변경 사항과 실행 검증

추적 변경은 이 보고서의 Resume 반영이다. raw 위치의 얇은 wrapper는 기존 smoke/제품 실행기의 증거 경로를 지정하고, 기존 normalize/aggregate 코드로 현재 결과와 역사적 대조군을 집계한다. 새로운 평가기·선정 계획·모니터링 시스템을 개발하지 않았다. 제품 실행 의미나 모델 입력을 바꾸지 않았다.

검증은 guarded cold/warm 준비, 실제 tags/ps/runner 확인, Core smoke 1회, PDF 요청별 1회, 기존 평가 패키지 import, 실제 network-none SWE evaluator import, 원본 initial ID·profile·manifest 비교, 실제 43건 실행과 공식 채점으로 수행했다. 집계의 source cohort·유일 ID·attempt=1·분모 합계·점수 범위·14,400초 상한 검사도 통과했다. 전체 pytest, 기존 43개 회귀, 설치 전체 감사는 반복하지 않았다. 제품/평가기 수정이 없어 새 구현 회귀를 만들지 않았다.

### 15.8 Wave 2 진입 재판정

12절 U07~U11 분석을 재사용한다. 이번에 새로 확인한 런타임·제품·벤치마크 증거만 반영한다.

| 독립 조건 | 최종 상태 | 이번 근거 |
| --- | --- | --- |
| RUNTIME_READY | BLOCKED, 재개 조건 기준 | identity·128K·실제 추론은 PASS. 현재 warm Commit 보호 기준 미충족 |
| CONTEXT_MANAGER_READY | PASS, 기존 범위 | 기존 원문/Artifact/예산 검증 재사용, 두 제품 요청의 실제 128K 유지. 전체 PDF 작업 성공을 뜻하지 않음 |
| MODEL_DRIVEN_ARCHITECTURE_READY | PASS, 지원 경로 | 소스 동일, 공통 Core 실제 discovery/nonce smoke 및 이번 동일 실행 경로 |
| BENCHMARK_EXECUTION_READY | BLOCKED, 현재 상태 | 평가 환경과 SWE 저장 공간은 복구됐으나 공통 메모리 gate로 실행기 중단 |
| BENCHMARK_BASELINE_READY | PARTIAL | 최신 43건/유효 38건 확보. BFCL 37·Tau2 15·SWE 5 미실행 |
| PRODUCT_READY | FAIL | PDF 두 요청 모두 파일 0, Host unverified, 구조화 완료 보고 미준수 |
| INDEPENDENT_MODEL_TRAINING_READY | PARTIAL | 독립 데이터 검토·연구 설계는 가능. 실제 학습 데이터/자원 preflight는 미수행이고 현재 자원 여유도 부족 |
| WAVE2_INTEGRATION_READY | FAIL | 제품 수용 미충족과 불완전 기준선. Wave 2 신규 코드 없음 |

**최종 판정은 Wave 2 통합 NO-GO다.** 낮은 모델 점수만으로 독립 연구를 차단하지 않는다. 독립적인 실패 데이터 검토·연구 설계는 착수 가능하지만 MK1 학습 실행이나 제품 통합 승인으로 확대하지 않는다.

### 15.9 남은 작업 감사 및 우선순위

1. **P0 공통 메모리 여유 복구.** 현재 loaded 상태에서는 기존 warm Commit 10 GiB, 추론 중 8 GiB 보호 기준을 유지한다. 새 cold 준비가 필요하면 RAM 16 GiB/Commit 24 GiB도 다시 충족해야 한다. 사용자 프로그램 종료·정리·환경 조정은 이번에 수행하지 않았다.
2. **P1 미실행 57건만 이어서 측정.** source/profile/Provider 조건과 원본 ID가 그대로라면 같은 run의 기존 resume 기능으로 BFCL 잔여 37건 → Tau2 15건 → SWE 5건을 진행한다. 43개 기록과 4개 미채점·1개 진단을 덮어쓰지 않는다. 누적 사용 2,030.43초를 초기화하지 않는다. 소스·평가 계약이 바뀌면 별도 cohort로 보존한다.
3. **P1 제품 수용·학습 후보 검토.** 파일 미생성·근거 없는 완료·원문 조회 누락을 실패 데이터로 다룬다. 이번 요청을 모델 오답만으로 재실행하지 않는다. 새 시스템 결함을 재현·수정한 증거가 생길 때만 정해진 제한 재실행 조건을 적용한다.
4. **P2 embedding/IDE 통합 실증과 진입 판정 보완.** 이번의 vector 0·파일 0 한계를 유지하고, 별도 승인된 후속 범위에서 기존 시스템의 실제 embedding 및 생성 파일 실행 증거를 보완한다. discovery·context·Todo·MCP·delegation을 재개발하지 않는다.

미측정은 잔여 57건, BFCL 전체 성능 개선, Tau2 장점 유지, SWE 해결률, embedding 공존 성공, 생성 파일의 IDE/readback/build 및 모든 내부 retry·불필요 호출의 의미 판정이다. **신뢰할 수 있는 최신 전체 기준선 확보는 아직 미완료다.** 디스크가 부족해서 중단한 이전 기록과 달리 이번 중단 원인은 공통 Commit 여유다.

### 15.10 원시 결과와 재현 경로

새 보고서 디렉터리·별도 그래프·프레젠테이션·중간 인계 문서를 만들지 않았다. B/C-OLD 원시 데이터를 복사하지 않고 기존 정본을 참조한다.

| 근거 | 경로 |
| --- | --- |
| 재개 초기 / 호스트 preflight | [resume-preflight.json](../../../.tmp/iris-benchmark/wave19-phase05/resume-preflight.json), [resume-host-preflight.json](../../../.tmp/iris-benchmark/wave19-phase05/resume-host-preflight.json) |
| 최초 준비 지연 / 실제 VERIFIED 준비 | [resume-runtime.json](../../../.tmp/iris-benchmark/wave19-phase05/resume-runtime.json), [resume-runtime-ready.json](../../../.tmp/iris-benchmark/wave19-phase05/resume-runtime-ready.json) |
| 실제 Core smoke 1회 | [resume-smoke.json](../../../.tmp/iris-benchmark/wave19-phase05/resume-smoke.json) |
| PDF 첫 실행 원시 요청·events·response·workspace | [product-react.json](../../../.tmp/iris-benchmark/wave19-phase05/product-react.json), [product-computer_vision.json](../../../.tmp/iris-benchmark/wave19-phase05/product-computer_vision.json) |
| 제품 실행 중 API / History 벡터 관측 | [resume-product-coexistence-host.json](../../../.tmp/iris-benchmark/wave19-phase05/resume-product-coexistence-host.json), [resume-product-observations.json](../../../.tmp/iris-benchmark/wave19-phase05/resume-product-observations.json) |
| 실제 Linux 평가 환경 | [resume-swe-environment.json](../../../.tmp/iris-benchmark/wave19-phase05/resume-swe-environment.json) |
| B 재사용 조건 / 현재 고정 profile | [resume-baseline-compatibility.json](../../../.tmp/iris-benchmark/wave19-phase05/resume-baseline-compatibility.json), [resume-profile.json](../../../.tmp/iris-benchmark/wave19-phase05/resume-profile.json) |
| C-NEW manifest·문항 결과·도구·평가기·호출 원장 | [현재 run](../../../.tmp/iris-benchmark/runs/wave19-phase05-cnew-resume-01/)의 manifest.json, items/, work/*/attempt-1/, normalized-results.json |
| 공식 결과·비용·공통 ID 비교 및 실패 집계 | [resume-analysis.json](../../../.tmp/iris-benchmark/wave19-phase05/resume-analysis.json) |
| 중단 당시 / 마지막 자원 관측 | [resume-memory-stop.json](../../../.tmp/iris-benchmark/wave19-phase05/resume-memory-stop.json), [resume-memory-recheck.json](../../../.tmp/iris-benchmark/wave19-phase05/resume-memory-recheck.json) |
| 기존 실행기 경로 지정 / 기존 집계 재사용 | [resume_probe.py](../../../.tmp/iris-benchmark/wave19-phase05/resume_probe.py), [finalize_resume.py](../../../.tmp/iris-benchmark/wave19-phase05/finalize_resume.py) |

IFEval/BFCL stdout·stderr는 같은 raw 디렉터리의 `ifeval.*.log`, `bfcl.*.log`에 있다. BFCL stdout 마지막의 `Commit safety reserve reached`와 문항 error가 중단 근거다. 제품의 실제 격리 DB·workspace·execution-store 위치는 각 product JSON의 sandbox에서 추적한다. 집계 재현 명령은 `python -X utf8 .tmp/iris-benchmark/wave19-phase05/finalize_resume.py`다. 제품·smoke wrapper는 첫 실행 증거가 있으면 덮어쓰기를 거절하므로 재측정 명령으로 사용하지 않는다.
