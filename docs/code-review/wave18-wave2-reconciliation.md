# Wave 1.8 → Wave 2 Roadmap Reconciliation

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-W2-RECON-2026-11-29 |
| 작성일 | 2026-11-29 |
| 관련 | `iris-agent-unified-runtime-wave2-brief.md` (원본 목적 유지) |
| 대상 | U07–U11 |
| 목적 | Wave 1.7/1.8 선행분을 반영해 재구현을 피한다. **Wave 2 ENTRY는 NO-GO** |

원본 Wave 2 브리프는 삭제·목적 변경하지 않는다. 아래는 상태 갱신 계획이다.

## U07 Agent Performance

| 분류 | 상태 |
|---|---|
| 현재 기반 | Adaptive context budget instrumentation, schema assemble/prune, tool error budget 존재 |
| 동적 Tool Profile | **REMAINING WAVE 2** (profiles 필드만 / 라우팅 없음 — 원본 브리프와 동일) |
| 고급 Context 최적화 / Prompt Cache | **REMAINING WAVE 2**; 실효 창 4096 관리만 확인 |
| 병렬 읽기 | **FOUNDATION READY** (부분) / 검증 잔여 |
| 남은 성능 검증 | **BLOCKED** until Wave2 entry green |

## U08 Memory & Skill

| 분류 | 상태 |
|---|---|
| Native Memory / Wiki 분리 | **FOUNDATION READY** with P1 teardown risk |
| Skill lifecycle | **FOUNDATION READY** (계약·일부 라이브); 고도화는 Wave2 |
| 기억 분류·절차 재사용 | **REMAINING WAVE 2** |

## U09 Orchestration

| 분류 | 상태 |
|---|---|
| 기본 Todo/Clarify/Delegate | **FOUNDATION READY 코드** but independent live: Clarify PASS, Todo **FAIL bar**, Delegate **UNVERIFIED** → Gate FAIL |
| 고급 planning / multi-agent | **REMAINING WAVE 2** |
| 상태 | **BLOCKED** for Wave2 start until Gate 06 green |

## U10 Provider & MCP

| 분류 | 상태 |
|---|---|
| Provider 계약 / Ollama /v1 | **FOUNDATION READY** (num_ctx strip + budget) |
| Native MCP | **FOUNDATION READY** (headless 10/10, gateway live PASS) |
| Gateway / Connections | **FOUNDATION READY** + human GUI UNVERIFIED |
| 외부 Provider 확장 | **REMAINING WAVE 2** |

## U11 Extended Capabilities

| 분류 | 상태 |
|---|---|
| Browser / Routine / Vision / Voice | **FOUNDATION READY** (제품 유지; TTS 계약 실패·실합성 재검증 잔여) |
| Computer Use / Image generate | **DEFERRED WAVE 2 / OUT OF SCOPE** for W18 absorb (status-only) |
| Hermes audit extras | DEFER-W2 rows → **REMAINING WAVE 2** selectively |

## Wave 3 보존

Research trajectory / headless batch / dataset export는 Wave 3 브리프 목적을 유지한다 (`DEFER-W3` 3행).

## 조치

Wave 2 ENTRY가 NO-GO이므로 신규 U07–U11 구현을 시작하지 않는다. 브리프 초안에 BLOCKED를 명시한다.
