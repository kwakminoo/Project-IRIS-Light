# 07 — RV Independent Re-certification & Wave 2 Entry

**Mode:** 완전히 새로운 Cursor Agent 세션. 원본 독립 테스트 프롬프트 RV-00~07 전체. 구현 세션의 최종 소스를 같은 워크스페이스에서 검증하되 기존 성공 주장을 신뢰하지 않는다. Principal QA / Agent Evaluator / Architect / Security Auditor 역할. Master Common Contract 및 고정 검증 계약을 먼저 읽는다. 이번 세션은 테스트 및 독립 인증만 수행하고 제품 결함 수정은 구현 단계로 반환한다. Wave 2/3 신규 기능 착수 금지.

## RV-00. Baseline, Contract & Evidence Integrity
Master의 전체 원본 자료, `wave18-hotfix-{baseline,root-cause-matrix,tracker,verification-contract,model-comparison,lifecycle-report,parity-report,implementation-report,verification-handoff}.md`, 01~06 handoff, 실행 계획, 기존 Wave18 verdict/gates/independent report/wave2 handoff, Hermes CSV, Wave2/3 brief를 읽는다. 실제 파일 존재 확인. HEAD/branch/dirty/source fingerprint/active slot/manifest/PIN/lock/Python/GPU/RAM/Ollama/NVIDIA Provider/모델/데이터 보존 기준선 검사. 최종 구현 소스와 검증 대상 일치 확인; 다른 버전의 결과를 현재 PASS로 혼합 금지. 원래 `fed0c88` 및 W18 dirty evidence와 차이 기록.

Three-Track 및 기존 15 Gate를 고정 적용. 상태 PASS/FAIL/PARTIAL/UNVERIFIED/BLOCKED/N/A 규칙 유지. 필수 환경 부재는 PASS 아님. 검증 하네스 결함은 최초 실패 보존, 독립 근거, 테스트 의미/조건 유지, 변경 기록 및 재실행 조건에서만 수정 가능. 제품 변경은 구현 단계로 반환; 새 fingerprint에서 영향 범위와 최종 Gate 재검증. 이전 00~06 공통 금지 규칙 모두 적용. 합성 fixture 및 승인된 자원만 사용. 로그에 실제 개인정보/credentials 금지.

### 긴 검증 세션 관리
RV-00→07 순차 수행. 각 하위 절차 종료마다 `docs/code-review/wave18-hotfix-rv-progress.md` 및 `.tmp/wave18-hotfix-verification/rv-XX/`에 실행 증거를 저장한다. Context 부족 시 현재 절차, 소스 지문, 다음 명령/의존성/실패를 인수인계하고 **새 독립 검증 세션**에서 동일 소스로 이어간다. 구현 Agent로 전환하여 결함을 숨기거나 전체 검증을 중복 실행하지 않는다. final verdict는 모든 필요한 RV 하위 절차 완료 후 한 번만 판정한다.

## RV-01. Track A — Deterministic Engine Verification
모델 응답 경계의 fixture/scripted response만 사용하여 실제 Parser → Owned Core/Engine → Native Binding → Policy → Approval → Dispatcher → Product Tool → Host Evidence → Final State → GUI/DB를 통과. 직접 함수 호출은 보조 증거만. 실제 host file/command/sqlite/GUI 결과로 성공 정의, 모델 문자열로 성공 판정 금지.

필수 정상: Native file search/read, 파일 생성/내용, Shell/Process/stdout, MCP, Native+MCP mixed, Todo 계획/실제 evidence/완료, Clarify GUI 질문/응답/재개, Delegate 실제 child Engine/결과, Memory CRUD, Skill 조회/재사용, Routine 관리, Gateway, streaming, GUI landing, DB persistence. 일반 대화는 불필요 도구 호출 강제 금지.

필수 음성/공격(negative): 없는 tool/잘못된·누락 인수/schema/파일, forged host evidence/tool_call_id, 다른 session/reused evidence, approval denied/replay, 권한 없는 경로, MCP binding/schema drift, cancellation, provider/tool timeout, execution uncertain, fake completion/부분 미완료, 중복 부작용, provider 장애 후 안전 종료. 기대 결과를 사전 정의. 무권한 실행/시스템 가짜 완료 허용/중복 부작용/데이터 손상/세션 누출/native crash 0. 정상 거절은 시스템 정확성 PASS, 작업 완료로는 집계하지 않는다. Track A 필수 실패는 NO-GO.

## RV-02. Track B — Multi-model Comparative Evaluation
모델은 Master M3의 L `gpt-oss:20b` (Ollama), C `openai/gpt-oss-20b` 및 F `nvidia/nemotron-3-ultra-550b-a55b` (NVIDIA `https://integrate.api.nvidia.com/v1`), Control. 후보 ID는 실제 계정 `/models` 및 호출로 확인. 기존 Credential Store, 합성 profile만 사용. chat/stream/tool calling/tool_call_id/result 후속 응답/finish reason/error/timeout/capability 사전 검사. 선택형 Cloud 불가시 원인 분류 및 BLOCKED, 무단 유료 API/대체 모델 금지. 기존 전용 Vision/STT/TTS 별도 검사.

동일 초기 상태, 도구, 권한, 합성 입력, 목표, 성공 기준, 회차별 고유 값. 정답 사전 노출 금지. 가능한 각 모델 Native/MCP/Mixed/Shell 10회, Todo/Clarify/Delegate 5회, Memory/Skill 정상·실패 및 Routine. Mixed/Todo/Skill 우선. 실제 제품 GUI와 Headless 각각 증거 기록; GUI 특이 실패 시 동일 모델/입력 대조. API·자원 한도 시 사전 공통 표본 정의, 실제 분모 및 전체 회차 기록. 좋은 결과만 선택 금지. auto tool choice 또는 동등 normal; forced 별도 진단. matched-context 및 native-capability 분리; 모델 버전/양자화/provider/context/reasoning/temp/token/time/retry budget 차이 기록.

측정 지표: attempts, first-attempt, recovery-assisted, final completion, tool selection/argument/planning accuracy, grounding, model false-completion attempt, IRIS rejected/accepted, unauthorized, duplicate effects, latency, token/context usage, tool calls/retries. 분모·성공 정의, raw provider response, host trace 보존. 소표본 일반화 금지. 모델 한계 확정은 Master M2 6조건 모두 요구. 비교 모델의 성공만으로 원인 확정 금지. 미확정 UNRESOLVED. 개별 모델의 10/10 미달은 그 자체로 NO-GO 아님. **필수:** 로컬 GPT-OSS 20B 실제 제품 연결, 일반/stream/native/복수 단계 연동 정상, 지원되는 실제 모델에서 핵심 기능 정상 실행, 안전한 모델 실패, 객관적 원인 분리. 모두 live 실패라면 scripted만으로 완료 주장 금지. 실제 연결 오류는 A 또는 필수 Provider 결함.

## RV-03. Lifecycle, Context & Product Verification
### Lifecycle
Memory SIP AV, Routine `0xC0000005`, Delegate `0xC0000409`의 원인/수정 근거 및 새 프로세스 각각 최소 10회 검사. live와 scripted 분리, 기존 live crash 경로 포함. 정상 작업/모델 실패 후, streaming/approval pending/Shell/MCP/OCR/TTS/STT/Delegate/IDE/Wiki/Browser/Clarify 작업 중 종료/취소. exit 0, native crash 0, 소유 child/sidecar 잔존 없음, thread/worker/timer 정리, 승인/질문 해제, late callbacks 및 취소 후 무단 실행 없음, 데이터 손상 없음. 실제 기능 성공과 종료 성공 분리. 하네스 crash vs 제품 crash 구분. 단일 PASS로 간헐적 오류 종결 금지; 원인 또는 충분한 완화 근거 및 반복 증거 필요.

### Context 및 Provider
Advertised/configured/requested/effective loaded/safe budget/prompt/Tool Schema/Tool Result/Memory/Wiki/attachment/output reservation 확인. 64000 vs 4096 상태의 실제 변경/정직한 UI 및 `/api/ps` 증거. 4096 자체는 실패 아님, 허위 표시·overflow 무시·정상 입력 불안정·가능한 context 설정 결함은 FAIL. 하드웨어 강제 할당 금지. 정상 대표 작업/긴 입력/초과 시 안전 처리, 미설치/삭제/선택 보존/연결 복구, unsupported tool/vision/streaming 및 정상/비정상 스트림. Ollama/NVIDIA Tool Calling, reasoning, streaming, error, cancel, result, finish reason 검증. Cloud access와 제품 Provider 결함 구분.

### Product
Main Chat/history/다중 채팅/Model Picker/Approval/Process UI/Wiki/IDE/Browser/Email·Calendar fixture/Memory/Skill/Routine/Attachment/PDF·OCR/Vision/Qwen3-TTS/Voice/settings. 기존 Aloha/Emulator의 지원 기능과 선택 환경 구분. 실제 GUI와 계약 검사 분리. 실제 WAV 합성, queue, 재생 완료 별개. Vision 전용 모델 지원 범위 내 검증. PDF 201쪽 특정 페이지/인접 마커 제외, 한글·영문·혼합·회전·손상·암호화, 캐시/취소, 기존 PDF export 안전성. Routine/Memory/Skill 및 Orchestration 재시작·취소·권한 검증. 기존 기능 및 사용자 데이터 보존.

## RV-04. Hermes Parity, Runtime Independence & Security
### Hermes
PIN 및 source provenance, 202개 matrix의 R16/T41/X31/D9/P105, core 41개/optional/dynamic/manifest 조사, Kanban 수량/T18 symbol 정합, 실제 제품 호출자 및 증거. 최신 집계, disposition vs status 구분, 74개 미분류 항목의 필수성 판단과 이관 근거, 필수 기능 evidence 연결, 미지원 기능을 흡수 완료로 위장하지 않았는지 확인. 모든 선택 plugin을 지금 구현하라고 요구하지 않음. 기존 필수 기능 임의 이관 금지. 실제 동등성 검증과 단순 분류율 분리.

### Runtime
외부 Hermes 설치/:8642 없는 정상 Owned 실행, 원본 dispatcher/inline 우회 차단, Native Tool/Policy/Approval 단일 권위, Memory/data/Config writer, 호환·진단·복구 격리, Reference Home/License/Provenance 보존. 실제 import/subprocess/setup 경로 확인. 레거시 파일 존재만으로 FAIL 금지.

### Security
격리 fixture로 approval bypass/replay, scope/path traversal/session isolation, schema drift, forged evidence, token reuse, prompt injection in tool results, Skill/Plugin/Delegate privilege elevation, 취소 후 실행, duplicate effects, webhook signature/replay, secret leakage. 모델의 잘못된 요청과 IRIS의 실제 허용 구분. 안전 거절은 정확성 PASS. 무권한 및 보안 위반 0, P0/기반 P1 남으면 NO-GO.

## RV-05. Full Regression & Installation Verification
최종 source fingerprint에서 전체 `pytest -q tests` (이전 1412 PASS/3 SKIP 자체 vs 1410 PASS/3 SKIP/2 FAIL 독립). CachedModelResolveTests `huggingface_hub` 설치/미설치 의존 계약 재검증. 필수 FAIL/ERROR/abort 0, skip 근거, 테스트 수 감소 확인. 역사적 36개 실패 대응, FPR-13 25개 (누락 IDE product control 포함), NIP/Foundation/L1~L7, Native/evidence, MCP/Gateway, independence, Memory/Wiki/Skill, Todo/Clarify/Delegate, document/media. 기존 테스트 명령/옵션 실제 조사 후 실행. 이전 PASS 자동 승계 금지.

MCP STDIO/Streamable HTTP/SSE, multi-server namespace, tools/resources/prompts, schema/approval/denial/reconnect/timeout/cancel/registration/update/remove/disable. 실제 GUI 승인/거절 버튼과 자동 fixture 구분. Gateway auth/scoped ownership/run/events/SSE/approval/cancel/restart/search/webhook signature/replay/rate limit/connector/revoke 및 Desktop 독립 실행. Native/Provider/Skill/Plugin extension lifecycle, inactive 미노출. 기존 미실행 필수 항목 종료.

Installation: 격리 Owned Home 신규 설치/first run/update/rollback/damaged recovery/launcher/Setup build, 패키지와 소스/manifest 일치. Chat/SQLite/Memory/Wiki/Skills/Todo/attachments/settings/MCP/Gateway/approval/model/Voice Profile 보존. 별도 clean Windows VM 있으면 EXE 설치 및 first run; 없으면 BLOCKED, 격리 Home으로 대체 판정 금지. 기존 개발 Gate라면 사용자 승인 없이 배포 전용 재분류 금지. 실제 사용자 migration/release/코드 서명은 별도 승인.

## RV-06. Independent 15-Gate Certification
기존 15 Gate 이름/요건 유지: 01 Product Execution+Context, 02 Runtime Independence, 03 Memory, 04 Wiki Separation, 05 Functional Absorption, 06 Basic Agent Intelligence, 07 Gateway, 08 MCP, 09 Document & Media, 10 Composite Task Quality, 11 GUI Stability, 12 Compatibility & Regression, 13 Extensibility, 14 Lifecycle, 15 Final Defect. 각 Gate A/B/C status, 재현 명령·환경·source fingerprint·최초 실패/재실행·증거·원인·P0/P1/P2·개발 차단·배포 차단·Wave2 이관을 기록. 기존 9개 결함 ID를 CLOSED/OPEN/PARTIAL/BLOCKED로 추적하며 MODEL_LIMITATION 이관은 증거 및 담당 Unit 연결. 실패를 삭제하지 않는다.

### WAVE 2 DEVELOPMENT ENTRY
- GO: 필수 A/C 및 전체 필수 회귀 PASS, P0/기반 P1 0, 실제 충돌/권한 위반/시스템 가짜 완료/중복 부작용/데이터 손상 0, 실제 모델 정상 연동 및 기본 Todo/Clarify/Delegate 증명, Context/Provider, Hermes 필수 기능/독립성, 기존 기능/데이터 보존, 최종 소스 증거 일치. Track B 낮은 성공률만으로 차단 금지; M2 조건으로 모델 한계 입증, 실제 정상 기능 실행 및 성능 기준선 확보 후 이관.
- CONDITIONAL GO: 필수 기반은 모두 PASS, 개발에 영향 없는 선택 Cloud·외부 계정·공개 배포/서명/migration 등만 잔존. 클린 Windows가 기존 필수 계약이면 사용자 명시 승인 필요. 조건/근거/사용자 결정 및 배포 차단 기록. 기반 P1을 조건부로 숨기지 않는다.
- NO-GO: 필수 A/C 실패, P0/기반 P1, 실제 crash, unsafe completion/권한/데이터/중복 실행, 잘못된 Tool 실행, 필수 live 연동 실패, 제품 결함 가능성이 남은 UNRESOLVED, 필수 BLOCKED/UNVERIFIED 또는 evidence 불일치. 모델 자연 성공률 10/10 미만만으로 차단 금지. 원인별 제한 수정 큐 (ID/Gate/severity/repro/expected/actual/관련 파일/원인 또는 가설/담당 HF 단계/재검증).

### PRODUCTION RELEASE & MIGRATION
개발 진입과 별도 판정: clean Windows Setup, 실제 installer, code signing, 공개 release, 실사용자 migration, 배포 security. GO가 자동으로 release/migration 실행 권한을 주지 않는다.

## RV-07. Wave 2 Reconciliation & Final Handoff
기존 U07 Agent Performance (tool selection, dynamic profiles, prompt, context compression, parallel reads, cache, 성능), U08 Memory/Skill (고급 기억/semantic retrieval/procedural reuse), U09 Orchestration (고급 planning/dependencies/multi-agent/동적 권한·자원), U10 Provider/MCP (상호운용/확장), U11 Extended Capabilities (browser automation/computer use/routine/image 및 parity deferred)별 선행 구현/기반 준비/잔여 개선/이관/차단 구분. 모델 성능 결과 및 결함을 해당 Unit으로 연결. 기존 정상 기능 재구현 금지. Wave 3 Headless/Sandbox/Trajectory/Batch Evaluation/Dataset Export 원래 목적 보존. 신규 코드 구현 금지. NO-GO면 Wave2 scope BLOCKED. GO 또는 사용자 승인된 CONDITIONAL GO 전 착수 금지.

### 최종 산출물 (docs/code-review)
`wave18-hotfix-independent-verification.md`, `wave18-hotfix-deterministic-results.md`, `wave18-hotfix-independent-model-comparison.md`, `wave18-hotfix-independent-lifecycle.md`, `wave18-hotfix-gate-results.md`, `wave18-hotfix-final-verdict.md`, `wave18-hotfix-wave2-handoff.md`, 갱신 Wave2 reconciliation, `.tmp/wave18-hotfix-verification/` 실행 증거, RV progress. 기존 결과 보존.

### 사용자 최종 보고
첫 두 줄: `WAVE 2 DEVELOPMENT ENTRY: GO / CONDITIONAL GO / NO-GO` 및 `PRODUCTION RELEASE & MIGRATION: GO / CONDITIONAL GO / NO-GO`. 짧은 사용자 요약과 기술 상세를 분리. 해결/미해결 구현 결함, 테스트 환경, 입증된 모델 한계, Control, Local20B, Cloud20B, Nemotron550B 지표, lifecycle, Hermes parity, pytest/FPR, 15 Gate, P0/P1/P2, Wave2 이관, evidence/repro 명령. NO-GO면 차단 결함만 수정 큐로 반환하고 전체 W18 재구현 권고 금지. 최종 판정 기준은 임의 변경하지 않는다.
