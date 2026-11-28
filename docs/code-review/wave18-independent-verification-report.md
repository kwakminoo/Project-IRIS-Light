# Wave 1.8 Independent Verification Report

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-IV-2026-11-29 |
| 작성일 | 2026-11-29 |
| 관련 | MASTER08 NO-GO → Wave1.8 구현 → 본 독립 검증 |
| 대상 | `https://github.com/kwakminoo/Project-IRIS-Light` 로컬 워크스페이스 |
| 목적 | Wave 2 진입 가능 여부 객관 판정 |

WAVE 2 DEVELOPMENT ENTRY: **NO-GO**

PRODUCTION RELEASE & MIGRATION: **NO-GO**

## 1. Executive Summary

독립 검증은 구현 보고서의 PASS를 승계하지 않았다. Headless 복합 작업(Native/MCP/Mixed)은 각 10/10으로 MASTER08의 headless 강점을 유지했다. 그러나 전체 pytest 2실패, Todo 라이브 3/5, Context 실효 4096 미해결, Memory 종료 AV(P1), 클린 OS BLOCKED, Delegate/GUI 반복 미완이 남아 Wave 2 필수 기반을 충족하지 못한다.

적용 원칙: **Prove It Works**, **Attack the Premise**(stale counts·handoff 불신), **Explain the Number**(4096 limiter).

## 2. Verified Source and Environment

| 항목 | 값 |
|---|---|
| HEAD | `98a029803bfae2fa5c34ef0d1568f38f2f3fa61d` (main) |
| Working tree | dirty 77 files (Wave1.8 uncommitted) |
| Independent WT SHA-256 | `ac4232bfaa5258c4eed8a39af55022fe4eadead61deef9c467bb6b7a86cf2777` |
| Vendor PIN | `a382af23f4c067d23463b5781958684c2cda82bc` |
| Active core | `iris-agent.slot-272facc0f5fd4b6f` |
| Engine probe | `probe_engine_python` → `None` (= no error) |
| Product Python | `.venv` 3.13.7 |
| Model | `gpt-oss:20b` available |
| Gateway :8642 | not listening |
| Setup.exe SHA-256 | `ED0E2ECE0C7821E904FD360952DBD5731F28A9DF1909C6B73EAEBC267FBE97BA` (handoff match) |

Evidence: `.tmp/wave18-verification/v18-00/`

## 3. Hermes Full Capability Audit Result

- Matrix 202 rows; classification rate 1.0; live status PASS rate **0.0**
- PIN provenance PASS; Kanban count prose mismatch; T18 symbol underclaim
- Detail: `docs/code-review/wave18-independent-hermes-parity-audit.md`

## 4. Agent Execution Reliability

| Suite | Result | First-clean | Recovery | Notes |
|---|---|---|---|---|
| Headless Native×10 | **10/10 PASS** | 7 | 3 | validate_wave17 |
| Headless MCP×10 | **10/10 PASS** | 10 | 0 | fixture auto-approve |
| Headless Mixed×10 | **10/10 PASS** | 8 | 2 | |
| Headless Shell×10 | **N/A** | — | — | harness is GUI-only |
| GUI tools×10 | **FAIL (1/1)** | — | — | Native+MCP ok; Mixed timeout; status PARTIAL |
| Host evidence unit | **20 PASS** | — | — | attack/completion/legacy |

False completion / unauthorized / duplicate side-effect: 0 in observed headless success paths.

## 5. Context and Provider

| Layer | Measured |
|---|---|
| Advertised context_length | 131072 |
| Config ollama_num_ctx | 64000 |
| Effective safe budget | **4096** |
| `/api/ps` after /v1 options 64000/8192/null | **4096** |

64000 vs 4096 is **managed**, not **solved**. Gate context effectiveness: **PARTIAL / cannot PASS**.

## 6. Functional Absorption

Independent V18-04 (`.tmp/wave18-verification/v18-04/`, peer [V18-04](e7db6500-6e4e-48ea-8671-b6596fa05f23)):

| Capability | Independent status |
|---|---|
| Memory GUI + Wiki hash | **PASS** this run (`exit=0`; sip AV not reproduced) |
| Skill list/view | **PASS** |
| Skill lifecycle reuse | **PARTIAL/FAIL** (create…enable host_ok; reuse no ToolResult) |
| TTS synthesize | **PASS** real WAV 24 kHz / 1.68s / nonzero bytes |
| Vision | **PASS** (retry; model `gemma4:12b`, not gpt-oss:20b) |
| Routine | **PASS** functional; process exit `0xC0000005` after |
| Session search | **PASS** |
| image.generate / computer_use / connections OAuth | **NOT_ABSORBED** (status-only) |

Suite TTS contract tests still FAIL (§12). Gate 05 remains **PARTIAL**.

## 7. Orchestration

| Capability | Independent live | Bar (≥5) |
|---|---|---|
| Todo | **3 PASS / 2 FAIL** | FAIL |
| Clarify | **5 PASS / 0 FAIL** | PASS |
| Delegate | **5 functional PASS** (exit0 3/5; 01·05 `0xC0000409`) | PARTIAL |

Todo failures: `expected one host proof, got 0`. Absorption follow-up: skill reuse ToolResult miss; vision retry aborted; routine AV. Do not use stale `counts.json`.

## 8. Runtime and Security

| Check | Status |
|---|---|
| product_no_gateway_spawn / ready_no_gateway | PASS |
| speaktools_single_authority / hermes_disabled | PASS |
| owned_lifecycle isolated | PASS |
| cancel_propagation / request_approval | PASS |
| Live security attack matrix (full) | PARTIAL (unit heavy) |

P0 security violations observed in this session: **0**.

## 9. MCP and Gateway

Focused W18 MCP/Gateway tests PASS. Gateway SSE/MCP live harness PASS with InternalSidecar. Headless MCP 10/10. Human GUI approve/deny **UNVERIFIED**.

## 10. Product Regression

| Run | Result |
|---|---|
| `pytest -q tests` | **1410 passed, 3 skipped, 2 failed** |
| Claimed by implementation | 1412 passed, 3 skipped |
| FPR-13 contracts | 17 PASS / 8 UNVERIFIED / 0 FAIL |

Failures: `CachedModelResolveTests` need `huggingface_hub` importable for `unittest.mock.patch` string target.

## 11. Lifecycle

Isolated Owned install/update/rollback/recovery PASS. Setup artifact hash matches. Clean Windows VM Setup/first-run: **BLOCKED**.

## 12. P0/P1/P2 Defects

| ID | Sev | Summary |
|---|---|---|
| D-W18-PYTEST-TTS-HF | P1 | Full suite 2 FAIL (hf_hub patch) |
| D-W18-TODO-HOST-PROOF | P1 | Todo live 3/5 |
| D-W18-CONTEXT-EFFECTIVE | P1 | Effective ctx 4096 vs advertised/request |
| D-W18-MEMORY-SIP-AV | P1 | Post-close sip AV (handoff; unresolved) |
| D-W18-DELEGATE-LIVE | P1 | Independent Delegate unfinished |
| D-W18-GUI-TOOLS-REPEAT | P1 | GUI×10 not independently closed |
| D-W18-CLEAN-OS | P1/BLOCKED | No clean VM |
| — | P2 | External accounts, human MCP deny, Task Scheduler wake |

P0: none observed.

## 13. 15 Gate Matrix

See `docs/code-review/wave18-gate-results.md`. Gate 06/12/15 FAIL; several PARTIAL/UNVERIFIED.

## 14. Development Entry Verdict

**NO-GO.** 기반 P1과 필수 검증 미완이 존재한다. CONDITIONAL GO로 낮추지 않는다.

## 15. Production Release Verdict

**NO-GO.** 공개 배포·실사용자 migration·코드 서명·클린 OS 미충족.

## 16. Wave 2 Updated Scope

See `wave18-wave2-reconciliation.md`. U07–U11 remain blocked for new work until entry green. Prefer foundation-ready reuse over reimplementation.

## 17. Remaining Risks

- Recovery-assisted headless success may hide argument fragility
- Classification inventory mistaken for parity
- Compat Hermes paths misused outside product contracts
- GUI variability (MASTER08 history)

## 18. Evidence Index

```
.tmp/wave18-verification/
  v18-00/  baseline
  v18-01/  hermes audit
  v18-02/  native-10 mcp-10 mixed-10 gui-tools-*
  v18-03/  context
  v18-04/  absorption
  v18-05/  orchestration (+ RECOUNT.md)
  v18-06/  runtime/security
  v18-07/  mcp/gateway
  v18-08/  pytest/fpr13
  v18-09/  lifecycle (peer)
```

## 19. Reproduction Commands

```powershell
cd C:\Users\kwakm\Desktop\Cusor-Project\Project-IRIS-Light-main
.\.venv\Scripts\python.exe -m scripts.validate_wave17 native --out .tmp\wave18-verification\v18-02\native-10 --attempts 10
.\.venv\Scripts\python.exe -m scripts.validate_wave17 mcp --out .tmp\wave18-verification\v18-02\mcp-10 --attempts 10
.\.venv\Scripts\python.exe -m scripts.validate_wave17 mixed --out .tmp\wave18-verification\v18-02\mixed-10 --attempts 10
.\.venv\Scripts\python.exe -m pytest -q tests --tb=line
.\.venv\Scripts\python.exe -m pytest -vv tests/test_tts_service_contract.py::CachedModelResolveTests --tb=short
.\.venv\Scripts\python.exe -m iris.system._check_fpr13_runner --out-dir .tmp\wave18-verification\v18-08\fpr13
.\.venv\Scripts\python.exe .tmp\wave18\ollama-v1-context-probe.py
.\.venv\Scripts\python.exe -m scripts.validate_wave17 gui-chat --product-tools --out .tmp\wave18-verification\v18-02\gui-tools-01
```
