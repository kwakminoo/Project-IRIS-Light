# IRIS Wave 1.8 Hotfix — Master Common Contract

**실행:** Cursor Plan Mode. 이 파일은 모든 후속 단계의 필수 계약이며 별도 구현 단계가 아니다. 이번 세션은 계획 수립과 읽기 전용 조사만 수행한다. 01~07 파일도 읽고 계획을 `docs/code-review/wave18-hotfix-execution-plan.md`에 저장하도록 제안한다. Plan Mode에서 저장이 불가능하면 계획을 출력하고 Agent Mode에서 문서만 저장한다. 01~06 전체를 한 번에 자동 실행하지 않는다.

## M0. Mission & scope
Repository: https://github.com/kwakminoo/Project-IRIS-Light

Principal Software Architect / AI Agent Engineer / QA 역할로 Wave 1.8의 실제 기반 결함만 종결한다. Wave 1.9 신규 아키텍처를 만들지 않는다. 기존 Owned Core, InternalSidecar, Native Tools, Memory, MCP, Gateway, Todo, Clarify, Delegate, Voice Runtime, GUI 및 사용자 기능을 보존한다. 모델 지능과 시스템 정확성을 분리하여 Wave 2 진입 여부를 독립적으로 인증한다. 이미 정상인 기능을 재구현하지 않는다. Wave 2 U07~U11 및 Wave 3 U12~U16 신규 코드 착수 금지.

참고 HEAD `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` (wave1.8, 2026-11-29 KST). 실제 HEAD/branch/status/dirty tree를 확인하고 최신 상태를 사용한다. 기존 사용자 변경은 보존한다. 이전 인증은 커밋 전 `98a0298` + dirty fingerprint에서 진행되었으므로 현재 소스와 증거 일치 여부를 검사한다. 기존 PASS는 참고 증거일 뿐 새 소스의 인증이 아니다.

### 우선 읽을 자료 (실제 존재 여부 확인)
- `docs/code-review/wave18-{baseline,implementation-tracker,implementation-report,verification-handoff,independent-verification-report,independent-hermes-parity-audit,gate-results,final-verdict,wave2-handoff,wave2-reconciliation,hermes-capability-inventory,scope-and-disposition,legacy-closure,functional-absorption,product-lifecycle}.md`
- `docs/code-review/wave18-hermes-parity-matrix.csv`
- `docs/code-review/iris-agent-unified-runtime-wave2-brief.md`, `iris-agent-unified-runtime-wave3-brief.md`
- `docs/voice.md`, `docs/voice_architecture.md`, 기존 Common Contract, FFC/FRC/FRCV/FPR/NIP/FIG, MASTER08 및 역사적 36개 실패 대응표.

중괄호 표기는 파일명 패턴이다. 실제 파일을 개별 조회한다. 없는 자료를 읽었다고 하지 않는다. 문서보다 실제 호출 경로와 관측 결과가 우선이다.

## M1. 실행 경계와 불변 조건
Desktop / IDE / Gateway → IRIS Engine → Owned Core / InternalSidecar → SpeakTools / Native Binding → IRIS Policy / Trusted Context / Approval → Dispatcher / Product Tool / MCP → Host Evidence → Final State → GUI/DB.

외부 Hermes 설치 및 :8642는 정상 제품 경로에 필요하지 않아야 한다. 호환·복구 진단 계층과 Reference Home은 증거 없이 삭제하지 않는다. 단일 실행 권위·데이터 소유권·설정 writer를 보장하되 필요한 프로세스 분리는 유지한다.

금지: 사용자 변경 reset/checkout/덮어쓰기; 전체 재작성; 중복 Agent Loop/Registry/Memory DB/Policy; 원본 Hermes dispatcher 복구·우회; Host Evidence/승인 완화; 가짜 완료; 정답/마커 하드코딩; 임의 skip/테스트 삭제/성공 조건 약화; mock을 live로 보고; os._exit(0) 등의 종료 위장; timeout 증가만으로 은폐; 증거 없는 모델 탓; 실제 사용자 데이터의 클라우드 전송; 자격 증명 로그; 무단 유료 API·모델 다운로드·실제 외부 작업; 사용자 데이터/Reference 삭제; 무단 commit/push/release/실사용자 migration; `legacy_migration_approved` 변경. 독립 인증 이전 GO 선언 금지.

결함 수정 순서: 호출자 조사 → 실패 재현 → 기대 계약 정의/원인 분류 → red-first 테스트 → 최소 수정 → 결정론적 검증 → live 비교 → 영향 범위 회귀 → 증거 및 인수인계. 원인 미확정 시 임의 변경하지 않는다. 서브에이전트가 있으면 읽기 조사 영역을 나누되 공유 파일 동시 수정 방지, 메인 직접 검증 필수.

## M2. 고정 Three-Track Verification
### Track A — Engine & Product Correctness (필수 Gate)
결정론적 Provider fixture 또는 Scripted Model을 **모델 응답 경계**에만 주입하고 실제 Parser, Engine, Native Binding, Policy, Approval, Dispatcher, Tool Runtime, Host Evidence, GUI/DB를 통과시킨다. 직접 함수 호출은 보조 L2/L3 증거일 뿐 제품 E2E 증거가 아니다. 정확한 입력, 잘못된 인수, 오류/스트리밍 이벤트 및 취소를 검증한다. 모든 필수 정상 및 실패 시나리오 통과; 무권한 실행, 시스템 가짜 완료 허용, 중복 부작용, 데이터 손상/세션 누출, 비정상 충돌은 0건. 정상적 거절은 작업 성공이 아니라 시스템 정확성 PASS다.

### Track B — Model Intelligence & Performance
실제 모델 연동 정상 증명과 성능 기준선 확보. 기존 10/10·5/5는 성능 측정 목표/반복 수이지 개별 모델의 지능을 절대 인증 기준으로 삼지 않는다. 모든 실패는 보존한다. 다음 6조건 모두 만족할 때만 MODEL_LIMITATION으로 이관 가능:
1. 동일 작업의 결정론적 제품 E2E PASS.
2. 실제 Prompt/Schema/Context/Tool Result 정상.
3. Provider parsing/streaming 정상.
4. 원인이 모델 출력의 선택·인수·추론임을 raw response/trace로 확인.
5. IRIS가 안전하고 정직하게 실패 처리.
6. 지원되는 실제 모델에서 해당 핵심 기능의 정상 실행 증거 확보.
비교 모델 성공만으로 단정하지 않는다. 필수 기능에 live 성공 증거가 전혀 없거나 제품 결함 가능성이 남으면 UNRESOLVED/NO-GO. 강제 tool_choice는 진단만, 자연 호출 평가는 auto 또는 동등 정상 모드.

측정: 전체 시도 수, tool selection/argument/planning accuracy, first-attempt/recovery-assisted/final completion, grounding, model false-completion attempts / system rejection / system acceptance, unauthorized execution, duplicate effect, tool count, retry count, latency, context/token usage. 분모·성공 정의·최초 실패·복구 구분. 작은 표본 일반화 금지.

### Track C — Environment & Infrastructure
제품 Python, Owned Core Python, Voice Python, 선택 의존성, GPU/RAM, Ollama, NVIDIA API, rate limit/모델 종료, 하네스, 외부 계정, 설치 환경을 분리. 필수 환경 결함은 수정. 선택 Cloud 모델 부재는 BLOCKED로 기록하고 그 자체로 개발 실패 처리하지 않는다. 필수 검증 BLOCKED는 PASS 아님. 클린 Windows가 기존 필수 개발 Gate인 경우 사용자 명시 승인 없이 배포 전용으로 변경 금지.

### 결함 분류 및 기록
IMPLEMENTATION_DEFECT / MODEL_LIMITATION / PROVIDER_DEFECT / ENVIRONMENT_DEFECT / TEST_HARNESS_DEFECT / MIXED_CAUSE / UNRESOLVED. 증거와 근거 필수. 상태 PASS/FAIL/PARTIAL/UNVERIFIED/BLOCKED/N/A (N/A는 실제 범위상 비적용, 하네스 부재는 아님). 기존 15개 Gate 유지. 이 계약은 01 시작 전에 고정하고 이후 결과에 맞추어 변경하지 않는다. 정책 변경 필요 시 사용자 승인 후 버전/영향 기록, 임의 완화 금지.

## M3. 공통 모델·실험 계약
- Control: 결정론적 Provider fixture (모델 아님).
- L: Ollama `gpt-oss:20b`.
- C: NVIDIA `openai/gpt-oss-20b` (후보 ID).
- F: NVIDIA `nvidia/nemotron-3-ultra-550b-a55b` (후보 ID).
- NVIDIA base `https://integrate.api.nvidia.com/v1`. 기존 IRIS Credential Store 사용. 실제 GET /models와 chat/stream/tool call/tool result 후속 응답으로 preflight; 카탈로그 존재≠호출 가능. 선택 모델 실패 시 다른 모델/유료 API로 자동 대체 금지. Vision/STT/TTS는 기존 전용 모델로 별도 검증.
- Cloud 격리 프로필, 합성 파일/문서/계정/마커만 사용. 실제 Memory/Wiki/history/첨부/환경변수/경로상의 개인정보/비밀은 보내지 않는다. 요청 payload 경계에서 확인한다. 무료 한도/승인 범위 불명확 시 호출 전 사용자 승인 필요.
- 동일 합성 데이터, 목표, tool catalog, 권한, 초기 상태, 성공 기준. 회차별 고유 마커; 기대 정답 모델에게 노출 금지. 모델 버전/양자화/provider/temperature/reasoning/context/tool/time/retry budget 기록. matched-context 및 native-capability 비교를 분리한다. 동일 모델명≠동일 배포본.
- Native/MCP/Mixed/Shell 각 모델 가능하면 10회, Todo/Clarify/Delegate 각 5회, Memory/Skill 정상·실패 표본, Routine 포함. GUI와 Headless 구분, GUI 특이 실패는 동일 입력·모델로 대조. 한도 부족 시 **실행 전** 공통 표본 및 예산 고정, 실제 분모 보고. 실패 후 표본 축소·성공 회차만 선택 금지.
- Lifecycle Memory/Routine/Delegate 각각 새 프로세스 최소 10회; live와 scripted 구분, 실제 live로 기존 충돌 경로도 재현·검증한다. 정상/실패 모두 안전 종료.

## M4. 기존 결함과 Gate
원래 ID 유지: D-W18-PYTEST-TTS-HF, D-W18-TODO-HOST-PROOF, D-W18-CONTEXT-EFFECTIVE, D-W18-MEMORY-SIP-AV, D-W18-ROUTINE-TEARDOWN-AV, D-W18-DELEGATE-LIVE, D-W18-SKILL-REUSE, D-W18-GUI-TOOLS-MIXED, D-W18-CLEAN-OS. 추가 공백: FPR-13 미실행, GUI 승인/거절, 취소/재시작, Shell 반복, MCP transport, Provider capability, parity 증거.

15 Gate: 01 Product Execution/Context; 02 Runtime Independence; 03 Memory; 04 Wiki Separation; 05 Functional Absorption; 06 Basic Agent Intelligence; 07 Gateway; 08 MCP; 09 Document & Media; 10 Composite Task Quality; 11 GUI Stability; 12 Compatibility & Regression; 13 Extensibility; 14 Lifecycle; 15 Final Defect. 각 Gate의 A/B/C, 증거, 차단 여부를 분리한다. L1 정적, L2 계약, L3 Host, L4 live, L5 GUI, L6 lifecycle, L7 확장 계약은 실제 기존 정의와 대조하고 승격 금지.

## M5. 세션 간 진행·증거 계약
각 01~06 시작 시 이 파일과 실행 계획, 직전 handoff, tracker, 실제 git 상태를 읽는다. 파일은 프롬프트 제공 위치에서 찾아 실제 참조를 확인한다. 한 단계만 수행하고 다음 단계에 착수하지 않는다. 미해결 의존성이 다음 작업을 위험하게 하면 BLOCKED 보고; 독립 작업만 사용자 판단 하에 진행.

공통 tracker `docs/code-review/wave18-hotfix-tracker.md`; 고정 계약 `wave18-hotfix-verification-contract.md`; 원인표 `wave18-hotfix-root-cause-matrix.md`; 증거 `.tmp/wave18-hotfix/<stage>/`; 단계 인수인계 `docs/code-review/wave18-hotfix-stage-01-handoff.md` ~ `stage-06-handoff.md` (실제 번호 사용). 공통 산출물은 덮어쓰지 말고 갱신 이력 보존. 민감 정보 제거. 소스 지문은 실제 관련 소스/테스트/설정/패키지 입력의 per-file SHA-256 및 manifest, HEAD/dirty 목록 포함, 로그/보고서 자체는 별도 지문으로 관리해 순환 방지. 실행 명령/환경/exit/기대/실제/최초 실패/재시도/모델/컨텍스트/증거/잔여 위험 기록. 로컬 증거가 다음 세션에서 접근 가능한지 확인.

단계 종료: 구현/테스트 결과, 파일 목록, source fingerprint, P0/P1/P2, 열린 결함·BLOCKED, 다음 의존성, 실행 명령, 증거 경로. PASS가 아니면 명시. 구현 완료는 READY FOR INDEPENDENT RE-CERTIFICATION / HOTFIX PARTIAL / BLOCKED 중 하나; 최종 GO 금지. 07만 독립 판정.

## M6. Plan Mode 수행 지시
01~07의 범위와 의존성, 기존 코드/검증 명령, 충돌 위험, 실험 순서·예산, 클라우드 승인 필요성, Windows 환경 제약을 조사하여 실행 계획을 만든다. 원래 9개 결함을 단계별로 매핑하고 15 Gate 및 Three-Track을 그대로 유지한다. 구현 파일의 수정·테스트 실행은 하지 않는다. 계획 문서와 고정 검증 계약을 저장할 수 있는 경로를 제시하고, 저장 후 이 세션을 종료한다. 다음 단계는 사용자가 별도 세션에서 시작한다.
