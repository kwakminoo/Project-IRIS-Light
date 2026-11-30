# 06 — HF Product Regression & Implementation Handoff

**Mode:** Agent. 원본 HF-07. Master, 실행 계획, tracker, 검증 계약 및 01~05 handoff를 읽는다. 이 단계는 구현 세션의 마지막 자체 회귀 및 인수인계다. 발견된 결함은 원래 담당 단계와 연계하여 최소 수정하고 재검증, 미해결은 정직하게 보고한다. 독립 최종 GO 선언 금지.

## 1. 현재 소스 고정 및 회귀
최신 HEAD/dirty, 실제 Python/slot/Provider 및 소스 지문 확보. 기존 검사 도구와 옵션을 조사하여 재사용. `python -m pytest -q tests`, 역사적 36개 실패 대응표, `python -m iris.system._check_fpr13_runner` (실제 --include-live/--include-gui/--include-lifecycle 등 확인), NIP/Foundation, `scripts.validate_wave17` native/mcp/mixed/gui-chat/gateway-mcp, `_check_foundation_data`, `_check_owned_lifecycle` 등 실제 명령 확인 후 실행. FPR-13 25개 고유 시나리오에서 빠진 IDE product control 포함. L1~L7 구분; 현재 소스의 필수 pytest FAIL/ERROR/native abort 없어야 함. 이전 1410 PASS /3 SKIP /2 FAIL 및 자체 1412 PASS /3 SKIP 비교. 테스트 수 감소·skip의 정당성 조사.

## 2. 필수 제품/보안 통합 검사
- Main Chat, streaming, history/restore, 다중 채팅 및 세션 격리, model picker, approval/Process UI, Wiki, IDE, Browser, Email/Calendar fixture, Routine, 설정, 기존 Aloha/Emulator의 지원 범위. 실제 계정/장치/선택 통합은 별도 환경으로 기록. 실제 GUI와 계약 검사 분리.
- Native search/read/file generation/Shell/stdout, mixed/MCP, Todo/Clarify/Delegate, Memory/Wiki/Skill/Session Search. 정확한 host proof 및 safe failure/cancel/restart, 실제 제품 GUI/DB 착지. 기존 기능을 mock으로 대체 금지.
- MCP STDIO/Streamable HTTP/SSE, 다중 서버, namespace, tools/resources/prompts, schema drift, binding, 승인/거절, reconnect, timeout/cancel, registration/update/disable/remove. 자동 fixture 승인과 실제 GUI 버튼 경로 분리. Gateway auth/ownership/scoped token/run/SSE/events/restart/search/cancel/approval/webhook signature/replay/rate limit/connector/revoke 및 Desktop gateway-free 실행. 확장 Native/Skill/Plugin lifecycle, 비활성 미노출 및 권한 경계.
- Document PDF, 한글/영문/혼합 OCR, 회전·손상·암호화, 201쪽 중 87쪽 exact marker/no neighbor, cache/invalidation, attachment change/delete, 취소, PDF export atomicity. Voice/STT/TTS/Vision 기존 전용 모델 검증; 실제 Qwen3 WAV 생성과 queue/replay/재생 완료 구분.
- 보안: forged evidence/tool ID, token reuse, path traversal, scope/session leakage, schema drift, prompt injection in tool results, Skill/Plugin/Delegate elevation, unauthorized side effect, 취소 이후 실행, uncertain retry, webhook replay/secret leak. 합성 fixture만 사용.
- Lifecycle: 02 반복 종료 결과 현재 소스 영향 확인, 작업 중 종료/취소 및 재시작 (Chat/stream/approval/Process/MCP/OCR/TTS/STT/IDE/Wiki/Browser/Delegate/Clarify), late event 및 자원 회수, 동시 채팅 결과 혼입 방지. 실제 exit code 확인.

## 3. 모델 평가 자체 검증
Control 필수 정상/실패 전수 검사. Master M3 조건을 유지하여 L/C/F 실제 모델 핵심 결함 비교 및 남은 대표 표본을 실행. 가능한 Native/MCP/Mixed/Shell 10회, Todo/Clarify/Delegate 5회, Memory/Skill 정상/실패 및 Routine. matched-context/native-capability, GUI/Headless, 최초/복구 분리. API 제한 시 사전에 고정한 공통 표본 적용, 실제 분모·모든 실패 보고. 실제 지원 모델의 core 정상 연동 증거 필수. 모델 한계는 M2의 6조건으로만 확정. 모델 성공률을 제품 정확성으로 혼동하지 않는다.

## 4. Installation & Data Preservation
격리 Owned Home 신규 설치/첫 실행/update/rollback/damaged slot recovery/launcher/Setup build 및 실제 source payload/hash 일치 확인. 보존 대상 Chat/SQLite/Memory/Wiki/Skill/Todo/attachments/settings/MCP/Gateway sessions/events/approval/model/Voice Profile. 복사본/합성 fixture만 사용. 별도 clean Windows VM 환경이 있으면 EXE 실제 설치 및 first run, 업데이트/복구 검증. 없으면 BLOCKED; 격리 Home을 클린 OS라고 보고 금지. 기존 필수 개발 Gate의 범위 변경은 사용자 승인 필요. 공개 서명/배포/실사용자 migration 금지.

## 5. 최종 구현 산출물 (docs/code-review 아래)
다음 자료가 모두 존재하고 일관되는지 확인: `wave18-hotfix-baseline.md`, `wave18-hotfix-root-cause-matrix.md`, `wave18-hotfix-tracker.md`, `wave18-hotfix-verification-contract.md`, `wave18-hotfix-model-comparison.md`, `wave18-hotfix-lifecycle-report.md`, `wave18-hotfix-parity-report.md`, 갱신 Hermes matrix, `wave18-hotfix-implementation-report.md`, `wave18-hotfix-verification-handoff.md`, `wave18-hotfix-stage-06-handoff.md`. `.tmp/wave18-hotfix/` evidence/source fingerprints, 실제 production changes 및 tests. 단계별 증거 보존. 00 계약을 실제 repo 문서에 고정했는지 확인.

최종 handoff: 시작/최종 HEAD, dirty/변경 파일, source fingerprint(대상 범위 명시), active core/model/environment, 해결/미해결 결함, 최초 실패 및 수정 후, A/B/C 결과 및 3모델 지표, P0/P1/P2, BLOCKED/UNVERIFIED, 명령 및 evidence, 필요한 독립 검증. 이전 9개 결함 ID 및 15 Gate 추적 유지. 최종 상태 READY FOR INDEPENDENT RE-CERTIFICATION / HOTFIX PARTIAL / BLOCKED. 07이 독립 재인증을 수행할 때까지 Wave 2 GO/완료 선언 금지. 다음 단계 자동 실행 금지.
