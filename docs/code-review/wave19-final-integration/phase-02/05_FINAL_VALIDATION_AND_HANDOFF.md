# Phase 02 — Final Validation and Handoff

2026-12-03 KST. Phase 02 문맥 관리 구현과 요청 범위의 검증을 마쳤다. 문맥 관리 대표 검증은 통과했지만 두 원본 PDF의 제품 작업 완료 기준은 통과하지 못했다. 이전 Phase 01 보고서는 당시 관측 기록으로 보존하며, 이번 실제 모델 검증으로 해소한 항목은 아래에서 구분한다.

## 최종 판정

### PDF 원인 분석 및 수정 후 재검증

후속 요청으로 시스템 결함 3건을 수정하고 두 원본 PDF만 각 1회 재실행했다. 컴퓨터비전의 빈 마지막 페이지 오분류는 해소됐지만, 이번 두 실제 모델 실행은 모두 도구 호출/파일 생성 0건으로 **unverified / 제품 수용 FAIL**이다. React의 이전 partial은 이전 실행 기록이며 이번 결과로 승격하지 않는다. 상세 원인·수정·CPU 94개/Core 81개 통과·실제 모델 증거는 [06_PDF_FAILURE_ANALYSIS_AND_REVALIDATION.md](06_PDF_FAILURE_ANALYSIS_AND_REVALIDATION.md)를 따른다. 아래 A/B 및 최초 PDF 검증 내용은 당시 관측 기록으로 보존한다.

### 동일 프롬프트 재요청에 따른 확인 (2026-12-03 KST)

작업 시작 시 이 Phase 02 구현, 단계별 실패/통과 기록과 실제 모델 A/B·PDF 산출물이 이미 작업 트리에 존재했다. 기존 변경을 보존하고 현재 코드에서 관련 검사를 다시 실행했다. `recheck-focused.xml`은 71개 통과, `recheck-core.xml`은 79개 통과/범위 밖 10개 제외다. 기존 calendar의 `datetime.utcnow` 경고 2건만 관측됐다. `git diff --check`도 통과했다.

`measure_context.py`를 기존 Scenario A SQLite와 저장된 모델 입력으로 재실행한 결과, `token-costs.json`의 전체 값이 이전 결과와 일치했다(전체 입력 추정 128292 → 1856). A/B 및 두 PDF의 저장 이벤트에서 실제 모델/도구 호출 수와 종료 상태를 확인했다. 이번 재확인에서는 런타임 코드를 추가 수정하지 않았으며 새로운 실제 모델 호출도 하지 않았다. 아래 실제 모델 결과는 기존 실행 증거다. 시스템 결함 수정 시에만 해당 실제 사례를 재검증하라는 요청에 따라 중복 GPU 실행을 생략했다. 아래 준비 상태 및 PDF 미완료 판정은 유지한다.

| 상태 | 판정 | 근거와 범위 |
|---|---|---|
| RUNTIME_PROFILE_READY | YES, 현재 설치 환경 | 실제 Qt → Engine → Core → GPT-OSS 20B 경로에서 131072 할당, Q8 KV, Flash Attention, parallel=1, high 전송 확인. 다른 PC의 설치 재현성은 미검증 |
| CONTEXT_MANAGER_READY | YES, 이번 범위 | 원문 보존·요구사항/실패 상태 유지·격리된 재조회·예산 보호·UI 회귀 검사 및 실제 A/B 통과 |
| PRODUCT_READY | NO | 최신 PDF 재검증은 두 건 모두 unverified. 이전 React partial 기록은 보존하며 상세 결과는 06 보고서 참조 |
| BASELINE_READY | NO / NOT_RUN | 전체 공식 Baseline은 이번 요청의 제외 범위 |
| GPU_VALIDATION_PENDING | NO, 이번 요청 시나리오 | 자원 조건을 확인하고 A/B와 기존 PDF 둘 다 실제 실행. 실패한 제품 수용 검증을 GPU 미실행으로 바꾸지 않음 |
| INDEPENDENT_MODEL_TRAINING_READY | CONDITIONAL | 독립 MK0 가능성 실험을 미실행 Baseline 때문에 차단하지 않음. 학습용 별도 preflight·데이터 검토·자원 확인은 NOT_RUN; 학습 준비 전체 통과 또는 학습 성공을 뜻하지 않음 |
| WAVE2_INTEGRATION_READY | NO | 제품 수용 기준 및 공식 Baseline 증거가 아직 부족 |

## 단계별 CPU 검증

각 단계는 먼저 실패하는 회귀 검사로 시작했다. 실패 산출물도 남겼으며 성공 검사 수에 합산하지 않는다.

| 단계 | 최초 실패 | 수정 후 근거 |
|---|---|---|
| 1. 원문 보존, 긴 코드/로그 참조, 현재 채팅 조회 | `stage01-red.xml` 3 실패 | `stage01-focused.xml` 23 통과/기존 opt-in 1 skip, `stage01-core/fast.xml` 79 통과 |
| 2. 작업 상태, Artifact 및 일반 첨부 연결 | `stage02-red.xml` 4 실패 | 경계/fixture 오류와 짧은 첨부 회귀를 수정. `stage02-short-attachment-fixed.xml` 12 통과, `stage02-final-core/fast.xml` 79 통과 |
| 2b. 실제 B에서 발견한 저장 필드 범위 안내 | `artifact-fields-red.xml` 1 실패 | `artifact-fields-fixed.xml` 36 통과, `artifact-fields-core/fast.xml` 79 통과, 실제 B 재검증 통과 |
| 3. 실제 wire 비용과 UI 구성 표시 | `stage03-red.xml` 2 실패 | **`stage03-focused.xml` 71 통과**, **`stage03-core/fast.xml` 79 통과** |

최종 71은 관련 기존 검사와 신규 11개를 포함한다. 단계별 숫자는 중복이 있으므로 총합으로 제시하지 않는다. 기존 `datetime.utcnow` 경고 2건이 있으며 실패는 없다. `git diff --check`는 통과했고 Windows 줄바꿈 경고만 있다. 전체 저장소 테스트는 실행하지 않았다.

중간 `stage02-contracts.xml`은 잘못 지정한 테스트 경로로 수집하지 못한 기록이다. `stage02-boundaries*.xml`의 실패에는 envelope/provider fixture 오류와 짧은 첨부 회귀, 그 assertion 이후 DB 정리가 실행되지 않아 발생한 Windows teardown 오류가 포함된다. 이후 통과 결과로 대체되지만 실패 기록을 삭제하지 않았다.

## 실제 GPT-OSS 대표 검증

실행 전 `resources-before.json`에서 학습 프로세스 없음, 관측 오류 없음, 다른 모델 할당 없음과 cold-load Commit 기준을 확인했다. 실행은 임시 DB/Wiki/Core home/Todo/IDE workspace를 사용했다. 시작 설정 화면만 생략하고 정상 MainWindow dispatcher, 도구 바인딩, host 권한·승인·완료 증거를 사용했다. HTTP 제어 서버를 열지 않는 프로세스 설정으로 UI 도구를 연결했다. 실제 사용자 대화 DB를 재작성하지 않았다.

- **A — PASS** (`product-A.json`): 합성 과거 대화에 요구사항과 정정, 테스트 실패, 긴 코드/로그를 넣고 실제 이어가기 1회. summary.md, 한국어 및 금지 조건과 미완료 상태가 유지됐다. 별도 요약 호출 0회. 대화 추정 126842 → 406, Provider 입력 usage 1129. 모든 변경 전후 토큰과 한계는 `04_CONTEXT_OPTIMIZATION_REPORT.md` 참조.
- **B — PASS** (`product-B-fields.json`): 원본 파일 읽기 성공 1회 → 기존 Artifact 저장 → 다음 턴 `/data/content` 150–152줄 조회 → `MARKER-K9` 확인 → 실제 `echo IRIS-B-42` stdout/exit 0 확인. 후속 턴 원본 읽기 재실행 없음. 모델 요청 7회, host 도구 시도 5회 중 2회는 인수 검증 실패이며 실제 원본 action을 실행하지 않았다.

이전 B 실패도 보존했다. `product-B.json`은 테스트 UI tool binding 누락, `product-B-fixed.json`은 파일을 session 첨부 범위에 등록하지 않은 harness 문제다. 이를 정상 제품 경계에 맞춰 수정했다. `product-B-scoped.json`에서는 모델이 JSON root의 줄을 파일 본문 줄로 혼동했다. 저장 필드/줄 수와 out_of_range 계약을 추가하고 실패 회귀 검사 후 B를 다시 실행했다. 반복 성공률이나 모델 순위 실험은 하지 않았다.

## 원래 React PDF 검증

`wave19-hotfix/phase-04-final/product-acceptance.json`의 원본 경로, SHA256, 사용자 요청을 그대로 재사용했다. 원본은 71페이지이며 hash 일치를 확인했다. 새 PDF fixture나 답안/구현 파일 목록을 모델에 주지 않았다.

최종 근거: `product-react-extraction.json`, `react-coverage.json`, `react-output-validation.json`, 제품 캡처 PNG.

- 71페이지 추출 성공, 요청에 완전 전달한 페이지 16개, 부분 전달 1개, 추가 조회 필요 페이지 55개(부분 페이지 포함). **추출 성공은 모델 전체 읽기와 다르다.** coverage는 정본 GUI model_content에서 수집했으며 Provider capture의 개인정보 마스킹 때문에 원문 재현과 구분한다.
- 모델 요청 5회, `project.write_file` 성공 4회. App.tsx, main.tsx, TodoList.tsx, App.css 생성. 추가 문서 범위 조회는 0회.
- 기존 설치 TypeScript로 TSX 3개 구문 및 상대 import 경로 확인 통과. package.json/index.html/TypeScript 설정이 없어 전체 typecheck/build는 NOT_RUN. 의존성을 새로 설치하지 않았다.
- 단순 Todo 목록 4파일은 전체 PDF 실습 구현 완료 근거가 아니다. 기존 Engine은 **partial**로 보존했다. 전체 구현·실행 수용 기준 FAIL.

앞선 `product-react.json`은 격리된 state 경로가 기존 IDE 설치 경로까지 바꾼 테스트 설정 문제로 사용자 요청 제출 전에 막혔다. 정확한 PID/commandline을 확인한 이 probe 프로세스만 종료했다. 기존 설치 경로를 명시한 다음 `product-react-installed.json`은 PDF 준비 30초 timeout으로 요청이 실행 전에 취소됐다. 준비 대기를 300초로 수정한 후 최종 실행을 했다. timeout 정리 중 Windows Qt access violation은 `product-faults.log`에 보존했으며 정상 제품 전체 안정성 통과로 처리하지 않는다. 초기 오류 일부는 공유 Phase 01 probe logger에 기록되어 그 로그도 그대로 남겼다.

## 원래 컴퓨터비전 PDF 검증

동일한 이전 시나리오의 원본 45페이지 PDF와 SHA256 및 요청 “이 자료에 있는 실습 코드들을 각각 구현해줘.”를 사용했다.

최종 근거: `product-computer_vision.json`, `computer-vision-output-validation.json`, 제품 캡처 PNG.

- 44페이지 추출·완전 전달, 1페이지 추출 실패/추가 확인 필요, full_read=false. 실패 페이지를 읽었다고 처리하지 않았다.
- 실제 모델 요청 1회. 모델은 답변에 Python 코드 블록 8개를 썼지만 **도구 호출 0회, 생성 파일 0개**, 추가 문서 조회 0회다. 기존 host 완료 판정은 **unverified**이고 최종 기록에는 완료 근거 없음이 남았다. GUI response 필드는 비어 있으므로 실제 생성 내용은 model_output, 판정은 completion/final_response 이벤트를 기준으로 검토했다.
- 답변 코드 8개 AST 구문은 통과했다. 이는 저장 파일 실행 성공이 아니다. 모듈 검색에서 PyQt5/pixellib 미설치가 확인됐고 필요한 weight/dataset/camera가 있다. 학습/다운로드/카메라 실행은 하지 않았다. 제품 파일 기반 import/build/safe execution은 NOT_RUN.
- 전체 구현 수용 기준 FAIL. 실제 파일을 쓰지 않은 행동과 미조회 범위를 문맥 예산 초과나 GPU 부족으로 설명할 근거는 없다. 코드 생성 능력의 전체 평가로 일반화하지 않는다.

개별 product JSON의 `original_scenario` 안 NOT_RUN/attempts=0은 복사한 **이전 Wave 기록**이다. 현재 실행은 바깥 `stage=finished`, turns/events를 기준으로 한다. 바깥 `PENDING_CONTENT_REVIEW`는 probe 당시 상태이고, 수동 검토 최종 판정은 이 보고서와 `final-status.json`이 권위다. 원본 실행 기록을 덮어쓰지 않았다.

## 학습 계약 대조 및 인계

인접 `IRIS-Model` 저장소의 `contracts/tool_schemas.json`, `tool_name_mapping.json`, `prompt_contract.json`, `contract_snapshot_report.md`, `reports/iris-mk0/preparation/04-tool-and-execution-contract.md`를 **읽기 전용**으로 대조했다. 기준 스냅샷 commit은 `1ef693859ad9ab3f2c124ea03bc56102953b68fa`다. 데이터셋 전체 trajectory 검증이나 학습은 하지 않았고 IRIS-Model 파일은 수정하지 않았다.

| 계약 | 대조 결과 / 다음 학습 준비에 필요한 항목 |
|---|---|
| `session_search` → `chat.search_past` | 고정 스냅샷은 query(required), limit(optional)만 존재. 기존 이름/required/default past 동작 유지. scope/current, message_id, start_line, line_count, column은 선택 확장; 새 예제에는 current와 past 경계 및 empty query+message_id 조회를 명시 |
| Artifact | 고정 스냅샷에는 artifact_read가 없음. 이전 Wave에서 추가된 기존 artifact_read 계약부터 별도 갱신 필요. 이번 선택 메타데이터 text_fields/range_status와 JSON pointer 기반 조회, 만료/권한/무결성 오류, 원본 action 재실행 금지 예제를 포함 |
| 결과 외곽/승인/증거 | 기존 action/status/data/error 외곽과 host 승인·범위·증거 소유 유지. metadata 추가를 성공 판정 근거로 사용하지 않음 |
| 문맥 참조 | 시간순 사용자 인용, assistant 미검증 메모, host Todo/실행 상태, 원문 메시지 ID를 구별하는 예제 필요. 현재 사용자 지시 우선 및 참조 내용의 untrusted 성격 유지 |
| 완료 판정 | partial/unverified/failed를 success로 바꾸지 않는 기존 원칙 유지. 이번 PDF 결과를 성공 학습 데이터로 승격하지 않음 |

이 대조는 새 계약과 고정 스냅샷의 차이를 설명하는 인계이며 새 학습 데이터의 검증 완료를 의미하지 않는다. 독립 MK0 학습 가능성 실험과 제품 Wave 2 통합 승인은 별개다.

## 최종 감사: 남은 일과 미실행 범위

확인된 제품 미완료 항목은 React 전체 실습의 추가 문서 조회·구현·빌드 증거, 컴퓨터비전 실제 파일 작성·누락 페이지 처리·실행 증거다. 이 결과 때문에 특정 문서 전용 parser나 새 hotfix 체계를 추가하지 않는다. 실패 시나리오의 실제 행동/증거를 다음 단계에 인계한다.

문맥 관리 자체의 알려진 한계는 긴 자연어 요구사항을 전부 보존하면 압축이 안전하게 거부될 수 있다는 점, 자동 Artifact 인덱스가 최신 실행의 제한된 메타데이터라는 점이다. 임의의 의미 요약기, 신규 Vector DB, 별도 Task Store는 추가하지 않았다. 정확성/보안/원문 보존을 절감률보다 우선했다.

Phase 01의 `.tmp/iris-benchmark/ollama-recovery-bin/ollama.exe` 기반 설치에서 실제 요청은 통과했지만 새 PC 배포/네이티브 payload 패키징은 미검증이다. 최종 `/api/ps`에서 GPT-OSS 할당은 없고 11437의 nomic embedding만 관측됐다. 다른 사용자 프로세스/서버를 강제 종료하지 않았다. `allocation-final.json`, `resources-final.json`에서 최종 Commit 여유 약 26.7GiB, 학습 프로세스/관측 오류 없음이 기록됐다. GPT 실행 중의 VERIFIED와 종료 후 MODEL_UNLOADED UI를 혼동하지 않는다.

공식 전체 Baseline, 전체 저장소 테스트, 다른 모델/양자화 비교, context 최대 크기 탐색, stress, QLoRA, 모델 병합/다운로드, IRIS-Model 변경은 NOT_RUN(요청 범위 제외). 변경은 작업 트리에 남겼으며 기존 사용자 변경을 보존했다. 커밋·푸시는 하지 않았다. 현재 증거로 Wave 1 제품 수용 완료 또는 Wave 2 통합 진입을 승인하지 않는다.
