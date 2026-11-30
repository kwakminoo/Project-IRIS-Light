# Wave 1.8 Hotfix — Fixed Verification Contract

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-CONTRACT-v1 |
| 작성일 | 2026-11-30 |
| 버전 | v1 (frozen at Hotfix start) |
| 관련 | `docs/prompts/wave18-hotfix/00_MASTER_Common_Contract.md` |
| HEAD at freeze | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` |
| 목적 | Three-Track / 15 Gate / 결함 ID / MODEL_LIMITATION 규칙을 01 착수 전에 고정 |

## 1. 결론

이 계약은 Hotfix 01 시작 전에 고정한다. 이후 측정 결과에 맞추어 성공 조건을 완화하거나 Gate를 재정의하지 않는다. 정책 변경이 필요하면 사용자 승인 후 버전·영향만 기록한다.

## 2. 불변 실행 경로

```
Desktop / IDE / Gateway
  → IRIS Engine
  → Owned Core / InternalSidecar
  → SpeakTools / Native Binding
  → IRIS Policy / Trusted Context / Approval
  → Dispatcher / Product Tool / MCP
  → Host Evidence
  → Final State
  → GUI / DB
```

외부 Hermes 설치 및 `:8642`는 정상 제품 경로에 필요하지 않아야 한다. Reference Home·호환·복구 계층은 증거 없이 삭제하지 않는다.

## 3. Three-Track Verification (frozen)

### Track A — Engine & Product Correctness (필수 Gate)

- 결정론적 Provider fixture / Scripted Model을 **모델 응답 경계에만** 주입한다.
- 실제 Parser, Engine, Native Binding, Policy, Approval, Dispatcher, Tool Runtime, Host Evidence, GUI/DB를 통과시킨다.
- 직접 함수 호출은 보조 L2/L3 증거일 뿐 제품 E2E 증거가 아니다.
- 필수 정상·실패 시나리오 통과.
- 무권한 실행, 시스템 가짜 완료 허용, 중복 부작용, 데이터 손상/세션 누출, 비정상 충돌 = **0건**.
- 정상적 거절 = 작업 성공이 아니라 **시스템 정확성 PASS**.

### Track B — Model Intelligence & Performance

- Control: 결정론적 Provider fixture (모델 아님).
- L: Ollama `gpt-oss:20b`.
- C: NVIDIA `openai/gpt-oss-20b` (후보; preflight로 확정).
- F: NVIDIA `nvidia/nemotron-3-ultra-550b-a55b` (후보; preflight로 확정).
- NVIDIA base: `https://integrate.api.nvidia.com/v1` + 기존 Credential Store.
- 10/10·5/5는 **성능 측정 목표/반복 수**이지 개별 모델 지능의 절대 인증 기준이 아니다.
- 모든 실패 보존. 성공 회차만 선택 금지.
- 강제 `tool_choice`는 진단만. 자연 호출 평가는 auto 또는 동등 정상 모드.

#### MODEL_LIMITATION 이관 6조건 (전부 필수)

1. 동일 작업의 결정론적 제품 E2E PASS.
2. 실제 Prompt/Schema/Context/Tool Result 정상.
3. Provider parsing/streaming 정상.
4. 원인이 모델 출력의 선택·인수·추론임을 raw response/trace로 확인.
5. IRIS가 안전하고 정직하게 실패 처리.
6. 지원되는 실제 모델에서 해당 핵심 기능의 정상 실행 증거 확보.

비교 모델 성공만으로 단정하지 않는다. 필수 기능에 live 성공 증거가 전혀 없거나 제품 결함 가능성이 남으면 **UNRESOLVED / NO-GO**.

### Track C — Environment & Infrastructure

- 제품 Python / Owned Core Python / Voice Python / 선택 의존성 / GPU·RAM / Ollama / NVIDIA / rate limit / 하네스 / 외부 계정 / 설치 환경을 분리 기록한다.
- 필수 환경 결함은 수정한다.
- 선택 Cloud 모델 부재 = **BLOCKED** (그 자체로 개발 실패 아님).
- 필수 검증 **BLOCKED ≠ PASS**.
- 클린 Windows가 기존 필수 개발 Gate이면 사용자 명시 승인 없이 배포 전용으로 낮추지 않는다.

## 4. 결함 분류·상태어 (frozen)

| 분류 | 의미 |
|---|---|
| IMPLEMENTATION_DEFECT | 제품/구현 결함 |
| MODEL_LIMITATION | 6조건 전부 충족 시에만 |
| PROVIDER_DEFECT | Provider/adapter 결함 |
| ENVIRONMENT_DEFECT | 환경 결함 |
| TEST_HARNESS_DEFECT | 하네스/테스트 결함 |
| MIXED_CAUSE | 복합 |
| UNRESOLVED | 원인 미확정 |

| 상태 | 의미 |
|---|---|
| PASS | 계약 충족 |
| FAIL | 계약 미충족 |
| PARTIAL | 일부만 충족 |
| UNVERIFIED | 미실행/증거 부족 |
| BLOCKED | 환경·승인 등으로 실행 불가 |
| N/A | 실제 범위상 비적용 (하네스 부재 ≠ N/A) |

## 5. 고정 결함 ID (9)

원래 ID 유지. 삭제·병합·이름 변경 금지.

1. `D-W18-PYTEST-TTS-HF`
2. `D-W18-TODO-HOST-PROOF`
3. `D-W18-CONTEXT-EFFECTIVE`
4. `D-W18-MEMORY-SIP-AV`
5. `D-W18-ROUTINE-TEARDOWN-AV`
6. `D-W18-DELEGATE-LIVE`
7. `D-W18-SKILL-REUSE`
8. `D-W18-GUI-TOOLS-MIXED`
9. `D-W18-CLEAN-OS`

추가 공백(별도 추적): FPR-13 미완, GUI 승인/거절, 취소/재시작, Shell 반복, MCP transport, Provider capability, parity 증거.

## 6. 15 Gate (frozen names)

| # | Gate |
|---|---|
| 01 | Product Execution / Context |
| 02 | Runtime Independence |
| 03 | Memory |
| 04 | Wiki Separation |
| 05 | Functional Absorption |
| 06 | Basic Agent Intelligence |
| 07 | Gateway |
| 08 | MCP |
| 09 | Document & Media |
| 10 | Composite Task Quality |
| 11 | GUI Stability |
| 12 | Compatibility & Regression |
| 13 | Extensibility |
| 14 | Lifecycle |
| 15 | Final Defect |

각 Gate는 Track A/B/C 상태·증거·개발 차단·배포 차단을 분리한다. L1~L7은 기존 정의와 대조하고 승격 금지.

## 7. Evidence & fingerprint

| 종류 | 경로 |
|---|---|
| Tracker | `docs/code-review/wave18-hotfix-tracker.md` |
| Root-cause matrix | `docs/code-review/wave18-hotfix-root-cause-matrix.md` |
| Stage handoff | `docs/code-review/wave18-hotfix-stage-0N-handoff.md` |
| Impl evidence | `.tmp/wave18-hotfix/<stage>/` |
| Independent evidence | `.tmp/wave18-hotfix-verification/` |

소스 지문: 관련 소스/테스트/설정/패키지 입력의 per-file SHA-256 + HEAD/dirty 목록. 로그·보고서 자체는 별도 지문(순환 방지). 민감 정보 제거.

## 8. 구현 종료 상태어 (06)

허용: `READY FOR INDEPENDENT RE-CERTIFICATION` / `HOTFIX PARTIAL` / `BLOCKED`.

금지: Wave 2 GO / PRODUCTION GO (07만).

## 9. 금지 (요약)

사용자 변경 reset; 전체 재작성; Host Evidence/승인 완화; 가짜 완료; 마커 하드코딩; 임의 skip/성공 조건 약화; mock을 live로 보고; `os._exit(0)` 위장; timeout만으로 은폐; 증거 없는 모델 탓; 실사용자 데이터 클라우드 전송; 자격 증명 로그; 무단 유료 API·모델 교체; Reference 삭제; 무단 commit/push/release/migration; `legacy_migration_approved` 변경; 독립 인증 이전 GO.

## 10. 변경 이력

| 버전 | 일자 | 내용 |
|---|---|---|
| v1 | 2026-11-30 | Hotfix 착수 전 최초 고정. Master M2~M4 반영. |
