# Wave 1.9 Hotfix — Phase 02–04 Implementation Plan

Phase 01 결론 확정일: 2026-12-02 KST. **이 문서는 구현 승인/완료 결과가 아니라 다음 작업의 범위·순서·완료 기준이다.** 이번 Phase에서는 제품 수정과 테스트 삭제를 하지 않았다.

## 목표와 우선순위

라벨 유무·언어에 관계없이 첨부 자료를 일반 에이전트가 읽고, 사용자 지정 폴더와 출력 형식을 계획해 구현하고, 실제 파일·검사 결과로 완료를 증명하게 한다. 새로운 PDF 실습 파서를 만들지 않는다. 기존 AttachmentStore, content.extract, 로컬 OCR/Vision, 프로젝트 파일/실행 도구를 사용한다.

P1: L01 자동 우회, L02 출력 계약 손실, L03 Vision 경계 차이, L04 취소·소유권 누락, L05 실패 성공 포장, L06 회귀 gate 누락. P2: 지시·skill 동기화, 전달 페이지 범위·완료 검증, Wiki 계약 불일치 및 테스트/레거시 정리. 이번 조사에서 P0는 확인하지 못했다.

## 공통 구현 규칙

각 stage는 독립적으로 검증 가능해야 한다. **failing regression/contract → 최소 변경 → focused check → 관련 Iris core → runtime 영향 시 실제 로컬 모델 턴** 순서를 지킨다. 회귀가 나오면 해당 stage 안에서 해결하기 전 다음 stage로 넘어가지 않는다. 실패 테스트를 지우거나 assertion을 약화해 통과시키지 않는다.

실행 전 현 Git/dirty diff 및 다른 작업자의 소유 파일을 다시 확인한다. 실행 히스토리 V2의 변경이 합쳐지기 전에는 임의로 덮어쓰거나 HEAD 버전으로 복원하지 않는다. user data/Home, 공식 결과, 원본 PDF는 read-only. 테스트 출력은 분리된 임시 workspace/Home/DB로 제한한다.

## Phase 02 — 정상 에이전트 경로 복구 (P1)

### Stage 02-A: red를 기본 gate에 연결

- 기존 `_check_lab_script_dump.py:93`의 현재 FAIL을 기준으로 한다.
- pytest 발견 가능한 최소 회귀를 만든다. 실제 `_execute_user_turn_body`/정상 continuation 경계를 fake worker/provider로 관찰하여, 원문 실습 요청이 일반 첨부 처리 뒤 agent dispatch에 도달하는지 검증한다.
- 라벨형 Python 문서만으로 끝내지 말고 라벨 없는 TSX/CSS fixture, 사용자 폴더명, 복수 PDF를 입력한다. agent를 우회하는 쓰기가 0회인지도 검사한다.
- 완료: 수정 전 FAIL, 실제 core/pytest 진입점에서 해당 검사 실행이 증명됨. `_check` 파일 존재만으로 완료하지 않는다.

### Stage 02-B: 자동 경로 제거

- `MainWindow._try_local_lab_dump`, `_on_lab_dump_ok/_err`, `_lab_dump_worker` 필드/분기 및 sole-caller `LabDumpWorker`를 제거한다. 참조 검색 후 삭제 범위를 정한다.
- 기존 AttachmentWorker → store → prepared context → agent 흐름 사용. 사용자 요청의 폴더명/기술 스택을 고정 규칙으로 다시 해석하는 대체 shortcut은 만들지 않는다.
- 일반 경로에 적용된 local Vision/취소/slot ownership/첨부 지속화가 동일 입력에도 적용되어야 한다.
- 이 단계에서는 남은 명시적 lab tool을 성공으로 간주하지 않는다. end-to-end 제품 완료 판정은 Phase 03 이후다.
- 완료: 새 route regression 및 기존 금지 assertion PASS; 두 대화 전환/사용자 취소/창 종료 상황에서 lab 전용 worker가 없고 일반 worker의 기존 취소 계약 PASS. 실제 local-model 턴에서 attachment→tool 요청을 관찰한다.

### Stage 02-C: 실패와 복구 경계

- 라벨 없음은 일반 문서 읽기 실패가 아니므로 정상 agent에 전달해야 한다.
- 권한/삭제/암호/손상/취소 오류는 기존 경계를 유지한다. 모든 오류를 fallback 성공으로 바꾸지 않는다.
- 초기 본문이 비었지만 유효한 attachment reference/부분 manifest가 있는 경우와 원본 접근 불가를 구분하는 red를 추가하고, 필요할 때만 공통 continuation을 최소 수정한다. 이미 존재하는 explicit page-range deferred 본문은 유지한다.
- 완료: 부적절한 자동 종료·성공 주장 없음; retry가 다른 대화의 첨부를 사용하지 않음; 로컬 모델 오류 회복 1턴 확인.

Phase 02 완료 기준: P1 자동 우회가 없어지고 기본 gate가 이를 잡는다. 이때 일반 도구가 여전히 legacy lab을 추천하면 Phase 03 미완료로 명시한다.

## Phase 03 — 문서 도구·프롬프트·완료 계약 통합

### Stage 03-A: 실습 전용 도구의 제품 표면 퇴역

- `content.dump_lab_scripts`를 범용 실습의 default/model-visible 도구에서 제외하고, SpeakGrant/catalog/Control 등록과 15h 지시를 일관되게 정리한다. source prompt/packaged skill/동기화 freshness 조건을 함께 검사한다.
- 외부 소비자 확인이 안 된 Python helper는 한 번의 전환 기간 동안 비노출 호환 코드로 보존한다. deprecated API 소비자가 확인되면 기존 explicit 호출만 유지하고 `count=0/errors`가 success가 아닌 명시적 실패가 되도록 검증한다. 새 helper나 implicit content.extract alias로 의미를 몰래 바꾸지 않는다.
- 판정 기준: 자동 경로와 모델 표면에서 전용 parser 의존 0. 직접 caller/동적 import/packaging/외부 API 호환을 확인한 항목만 물리 삭제. 사용자 학습된 스킬/기억은 일괄 삭제하지 않는다.
- red: 라벨 없는 자료 요청의 tool plan에 lab tool 없음; 미등록 tool이 fallback으로 실행되지 않음; live 설치 memory가 다시 15h를 되살리지 않음.
- 완료: source·registry·model schema·동기화 결과 일치, 실패 성공 포장 없음. 기존 사용자 지시·memory 본문을 보존한 temp-home sync 검사 PASS, 실제 로컬 모델 턴 확인.

### Stage 03-B: 범용 문서 evidence와 전체 작업 완료

- 기존 page_from/page_to·total_pages·page_status·incomplete·캐시·OCR를 재사용한다. 필요한 페이지를 여러 번 읽는 경로로 24k/80k 컨텍스트 제한을 다룬다.
- 추출된 페이지 상태와 실제 모델에 전달된 본문 범위를 구분한다. 최소한 truncated/incomplete가 있으면 전체 읽음/전체 구현 완료가 되지 않는 red를 둔다. 새 대형 문서 framework는 만들지 않는다.
- code extraction은 literal dump와 다르다. 원본의 반복 수정 단계, 여러 페이지에 걸친 함수/컴포넌트, 파일명 오타, TSX/CSS/config 파일을 evidence로 계획한다. 폴더·프로젝트·언어는 사용자 요구를 따른다.
- mixed/scanned/long/empty/encrypted/broken/cancelled fixture, 중복 filename 모호성, 다른 workspace 접근 거절, 파일 변경 캐시 invalidation을 유지한다.
- 완료: 지정 폴더에 기대하는 언어·파일이 생기고 기존 파일 overwrite 정책을 통과하며, 페이지별 구현 대응표와 실제 typecheck/build/test 결과가 있다. 누락·읽기 실패는 실패/부분 완료로 표시한다.

### Stage 03-C: 기록·컨텍스트 개선과 합류 검증

- 타 작업의 ExecutionHistory V2를 재구현하지 않는다. 확정된 저장 인터페이스에 맞춰 긴 document tool result의 관찰 지점을 검증한다.
- 1999/2000/2001/10000/100000자와 49/50/51/100개 리스트, 한글/emoji/중첩 payload를 실제 transport→provider 입력, sanitized store, 2,000자 preview로 나누어 검사한다.
- 기록 ON/OFF가 inference payload를 바꾸지 않고 observer 실패가 모델/tool 실행을 끊지 않아야 한다. 보안 마스킹·budget·omission 이유는 유지한다.
- 완료: 문서 범위 재조회와 기록 보존이 함께 PASS. UI preview 길이만 보고 모델 tool truncation이라고 판정하지 않는다. 실제 local-model 턴에서 읽기→파일 생성→검증을 확인한다.

Phase 03 완료 기준: 원문 요청과 동급의 라벨 없는 문서가 agent의 일반 도구로 끝까지 처리되고, 전용 parser 지시로 되돌아가지 않는다. 원본 전체의 기대 파일/학습 단계 범위가 아직 불명확하면 “모두 구현” 완료를 선언하지 않는다.

## Phase 04 — 테스트·레거시 정리 및 출시 검증

### Stage 04-A: 테스트 disposition 적용

- [테스트 목록](03_TEST_INVENTORY.md)의 REWRITE/MERGE 순으로 진행한다. KEEP 계약을 대체 테스트로 매핑하기 전 삭제하지 않는다.
- core smoke의 발견 누락을 막는 기본 gate와 opt-in GUI/live 목록을 명확히 한다. 중복 gateway setup alias는 정본 runner 호출로 통합하되 외부 호환 wrapper는 필요하면 남긴다.
- source-token 검사를 주요 behavior 검사로 보강한다. legacy calendar tag helper와 실제 calendar normalization/storage tests를 구분한다.
- 이미 H1 DOM을 검사하는 scroll/typography tests를 유지한다. hidden `_log`는 remaining caller별 이관 증거 없이 없애지 않는다.
- 완료: 빠른 gate에서 lab 재도입 mutation이 실패함을 확인; 빈 수집을 PASS로 처리하지 않음; 모든 삭제에는 대체 보장 또는 폐기된 기능 증거가 존재.

### Stage 04-B: 나머지 P2 및 호환 계약

- Wiki local raw-save의 실제 예외와 시스템/skill 설명을 일치시킨다. 원본 복사·원본 경로/ID 처리 계약 유지. Wiki 전체 runtime 재설계는 하지 않는다.
- 구 email/calendar prompt/tag helper는 외부 호출·dynamic import·테스트 참조를 확인한 함수만 퇴역 후보로 정리한다. `normalize_start_at`와 실제 도구는 유지한다.
- Owned Core/CLI alias/진단 gateway/import 호환/설치 asset는 별도 출시·복구 증거 없이 삭제하지 않는다.
- 완료: active product route, compatibility-only, reference-only의 근거가 문서화되고 새로운 이중 executor가 없음.

### Stage 04-C: 통합 acceptance

1. 현재 소스로 실행된 별도 테스트 인스턴스를 사용하고 loaded build/source identity를 남긴다. 사용자의 실행 중 앱을 임의 종료하지 않는다.
2. 원본 SHA가 일치하는 `13. 리액트2.pdf` 또는 동급 synthetic fixture로 전체 문서→지정 폴더→TSX/CSS/config→build를 검증한다.
3. 다른 언어, 여러 첨부, 첨부 없이 후속 재질문, 긴 문서 페이지 재조회, OCR/Vision 미가용, 취소/close/대화 전환, 실패 후 복구를 검사한다.
4. 모델/도구 선택 단계가 실제 수행됐다는 trace, host tool 성공/파일 readback/build evidence 및 불완전 상태를 저장한다. model prose만으로 성공 판정하지 않는다.
5. 관련 Iris core/GUI 검사를 실행하고 공식 벤치마크 **전체는 실행하지 않는다**. benchmark plumbing unit은 필요할 때만 사용한다.
6. 최종 잔여 작업을 P0/P1/P2, VERIFIED/UNVERIFIED로 따로 보고한다. P1 미해결 또는 전체 구현 증거 부족이면 release gate FAIL.

## 제거·유지·제외 목록

| 처리 | 대상 |
|---|---|
| Phase 02 제거 | 자동 lab intercept, 전역 worker, 전용 콜백/필드, sole-caller worker 파일 |
| Phase 03 제품 표면에서 제거 | 범용 실습용 `content.dump_lab_scripts` 광고/기본 선택/15h 지시. 명시적 외부 API는 소비자 증거에 따라 제한된 호환 기간 |
| 보존 | AttachmentStore ID/권한/경로 탈출 방지, content.extract page ranges, OCR/Vision 로컬 제한, 캐시, context budget, original file overwrite 보호 |
| 보존 | Native Gateway와 기존 Control/alias 계약, Owned Core 동적 imports/CLI 호환/설치 및 license asset, Wiki 원본 보존, calendar normalization, 사용자 history |
| 별도 조사 후 함수 단위 처리 | 구 Calendar text-op/prompt 및 email context helper, hidden `_log` 잔여, legacy comparison runner |
| Hotfix 제외 | IRIS 고유 실행 프로토콜 재설계, 설치/초기 환경 구성 변경, 학습 프로토콜 핵심 변경, IRIS-Model 학습·양자화, Wave 3, vLLM, 동적 Parallel, 범용 실행 프로필, 전체 공식 benchmark, 사용자 데이터 migration/삭제 |

## 최종 잔여 감사

Phase 01은 직접 원인·회귀 커밋·현 호출 경로·원본 추출 비교·테스트 수집 누락을 확인했다. 남은 구현은 Phase 02–04이며 이번 조사에서 고치지 않았다. live byte identity/원래 API trace/외부 tool 소비자/실제 프로젝트 build/모든 GUI 동적 경로는 후속 증거가 필요하다. 이 미확인을 숨기기 위해 과거 보고서의 PASS를 가져오거나 원본 코드 구현을 수행하지 않는다.
