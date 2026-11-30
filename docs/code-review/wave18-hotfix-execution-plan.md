# Wave 1.8 Hotfix Execution Plan (Master Contract Lock)

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-PLAN-2026-11-30 |
| 작성일 | 2026-11-30 |
| 관련 | `docs/prompts/wave18-hotfix/00_MASTER_Common_Contract.md` |
| 대상 | Project-IRIS-Light HEAD `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` |
| 목적 | Hotfix 01~07 직렬 실행 계획 고정. 본 문서는 구현이 아니다. |

## 1. 결론

Wave 1.8의 실제 기반 결함만 단계별로 종결한다. Wave 1.9/2/3 신규 아키텍처·U07~U16 착수 금지. 이미 PASS인 자산은 재구현하지 않는다. 01~06을 한 세션에서 자동 연쇄하지 않는다. 최종 GO는 07만 선언한다.

## Principles applied

- **Sequence Work into Verifiable Units** — 00→07을 한 세션·한 단계씩, 각 단계가 handoff+fingerprint로 끝난다.
- **Foundational Thinking** — 데이터/실행 권위(Owned Core, Host Evidence, Policy)를 유지한 채 결함만 고친다.
- **Prove It Works** — 이전 W18 PASS는 참고 증거일 뿐; 현재 HEAD 지문에서 재인증한다.
- **Laziness Protocol** — 최소 수정, 정상 경로 재작성 금지.
- **Attack the Premise** — Memory/Routine/Delegate crash를 동일 원인으로 가정하지 않는다 (02).

## Current repo facts (measured 2026-11-30)

| Item | Value |
|---|---|
| HEAD | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` (`main`, clean) |
| Prior auth baseline | `98a0298` + dirty WT SHA `ac4232bf…` (77 files) — **현재 소스 인증 아님** |
| Prior verdict | WAVE2/PRODUCTION **NO-GO** |
| Hotfix prompts | `docs/prompts/wave18-hotfix/` (ZIP에서 복사) |
| Prior evidence | `.tmp/wave18-verification/v18-00…09,v18-contracts/` 접근 가능 |
| Setup.exe | 존재; clean Windows VM은 없음 → `D-W18-CLEAN-OS` **BLOCKED** 유지 |

## Artifact destinations

1. Prompts → [`docs/prompts/wave18-hotfix/`](../prompts/wave18-hotfix/) (`00`~`07`, README)
2. 본 계획 → [`docs/code-review/wave18-hotfix-execution-plan.md`](wave18-hotfix-execution-plan.md)
3. 고정 계약 → [`docs/code-review/wave18-hotfix-verification-contract.md`](wave18-hotfix-verification-contract.md)
4. Tracker / RCA → `wave18-hotfix-tracker.md`, `wave18-hotfix-root-cause-matrix.md` (01에서 생성)
5. Evidence → `.tmp/wave18-hotfix/<stage>/` (구현) / `.tmp/wave18-hotfix-verification/` (07만)

## Dependency graph

```mermaid
flowchart TD
  M0[00 Master Contract and Plan]
  S01[01 Baseline Env pytest TTS]
  S02[02 Lifecycle Qt teardown]
  S03[03 Context Provider]
  S04[04 Agent Reliability]
  S05[05 Hermes Parity]
  S06[06 Product Regression Handoff]
  S07[07 Independent Recert]
  M0 --> S01
  S01 --> S02
  S02 --> S03
  S03 --> S04
  S02 -.->|Delegate exit shared| S04
  S04 --> S05
  S05 --> S06
  S06 --> S07
```

- **직렬 필수:** 01→02→03→04→05→06→07 (한 단계만; 자동 연쇄 금지)
- **부분 병렬 금지 기본:** 공유 파일(`MainWindow` teardown, provider/context, todo_host, validate harness) 충돌 위험
- **BLOCKED 시:** 의존 단계 중단 보고; 사용자 판단 하에서만 독립 작업 진행

## Defect → stage map (IDs preserved)

| Defect ID | Stage | Gate | Repro anchor |
|---|---|---|---|
| D-W18-PYTEST-TTS-HF | **01** | 12 | `pytest …CachedModelResolveTests` |
| D-W18-MEMORY-SIP-AV | **02** | 03/11 | `gui-chat --product-memory` |
| D-W18-ROUTINE-TEARDOWN-AV | **02** | 04/11 | routine_live → exit `0xC0000005` |
| D-W18-DELEGATE-LIVE (exit abort) | **02** (+04 functional) | 06 | delegate_live ×5 post-PASS `0xC0000409` |
| D-W18-CONTEXT-EFFECTIVE | **03** | 01/15 | ollama-v1-context-probe; 131072/64000 vs 4096 |
| D-W18-TODO-HOST-PROOF | **04** | 06 | todo_live 3/5 host proof 0 |
| D-W18-SKILL-REUSE | **04** | 05/13 | skill_lifecycle reuse ToolResult 누락 |
| D-W18-GUI-TOOLS-MIXED | **04** | 11 | gui-chat `--product-tools` Mixed 180s timeout |
| D-W18-CLEAN-OS | **06** record / **07** judge | 14 | VM 없으면 BLOCKED; 배포-only 재분류는 사용자 승인 필요 |

추가 공백 (단계 소유): FPR-13 미완·GUI 승인/거절·취소/재시작 → **06/07**; Shell GUI 반복·MCP transport/human deny → **04/06/07**; Provider capability honesty → **03**; parity live ≠ classification → **05**.

## Do-not-touch PASS assets

Headless Native/MCP/Mixed 10/10, host-evidence units, no-:8642 product path, gateway SSE/MCP fixture, isolated owned lifecycle, Hermes 202-row inventory classification (≠ live parity).

## Three-Track (frozen)

상세는 [`wave18-hotfix-verification-contract.md`](wave18-hotfix-verification-contract.md). 요약:

- **A (Gate):** deterministic Provider fixture at model boundary only; real Parser→Engine→Policy→Approval→Dispatcher→Host Evidence→GUI/DB.
- **B:** L=`gpt-oss:20b`, C=`openai/gpt-oss-20b`, F=`nvidia/nemotron-3-ultra-550b-a55b`; Control fixture. MODEL_LIMITATION only if all 6 Master conditions hold.
- **C:** product/Core/Voice Python, GPU/RAM, Ollama, NVIDIA, harness, clean OS. Essential BLOCKED ≠ PASS.

## Experiment budget (fixed before live C/F)

| Cohort | Target n | Notes |
|---|---|---|
| Native/MCP/Mixed/Shell per model | 10 | Shell headless N/A → GUI path |
| Todo/Clarify/Delegate per model | 5 | Clarify prior 5/5 preserve |
| Memory/Routine/Delegate process exits | ≥10 each | scripted vs live separated |
| Cloud C/F | preflight in 01 | **Live calls only after user approval** if quota/paid unclear; no auto model swap |

Synthetic markers only. No real Memory/Wiki/history/PII to cloud.

## Stage checklists (owner runs one stage)

### S00 — Master Contract + Plan (done)

- [x] Read Master + 01~07 from ZIP extract
- [x] Confirm git `fed0c88` clean vs prior `98a0298` dirty auth
- [x] Copy prompts → `docs/prompts/wave18-hotfix/`
- [x] Write execution-plan + verification-contract
- [x] Stop; no production code/tests in S00

### S01 — Baseline & Environment (done 2026-11-30)

- Depends on: S00 docs on disk
- Prompt: `docs/prompts/wave18-hotfix/01_HF_Baseline_And_Environment.md`
- Touch: `tests/test_tts_service_contract.py` only (product `tts_service.py` unchanged); avoid forcing `huggingface_hub` into product venv
- Deliver: `wave18-hotfix-{baseline,root-cause-matrix,tracker,model-comparison}.md`, `stage-01-handoff.md`, `.tmp/wave18-hotfix/01/` — **written**
- Verify: CachedModelResolveTests green; full pytest **1413 passed / 3 skipped**; NVIDIA `/models` recorded (C absent; F catalog-only pending approval)
- Exit: TTS harness fixed; **do not start 02** — stopped here
- [x] Baseline + RCA + tracker + model-comparison draft + handoff + fingerprint

### S02 — Lifecycle / Qt teardown

- Depends on: stage-01-handoff
- Prompt: `docs/prompts/wave18-hotfix/02_HF_Lifecycle_Repair.md`
- Investigate separately: Memory SIP AV, Routine `0xC0000005`, Delegate `0xC0000409`
- Verify: ≥10 new-process exits each; exit 0; no owned child leak; affected pytest/FPR
- Deliver: `wave18-hotfix-lifecycle-report.md`, `stage-02-handoff.md`, `.tmp/wave18-hotfix/02/`

### S03 — Context & Provider

- Depends on: 01/02 handoffs
- Prompt: `docs/prompts/wave18-hotfix/03_HF_Context_And_Provider.md`
- Preserve W18 choice: no unsupported `num_ctx` on `/v1`; honesty of advertised/configured/effective
- Verify: `/api/ps` evidence; UI honesty; overflow safe-fail; Ollama vs NVIDIA adapter cases
- Deliver: `wave18-hotfix-context-provider-report.md`, update model-comparison, `stage-03-handoff.md` — **written**
- Exit: CONTEXT-EFFECTIVE **PASS**; Cloud C/F unchanged BLOCKED; **do not start 04**
- [x] Layers + GUI gauge + live probe + fingerprint + handoff

### S04 — Agent reliability (Plan→Agent inside stage)

- Depends on: 01~03; shares Delegate exit with 02
- Prompt: `docs/prompts/wave18-hotfix/04_HF_Agent_Reliability.md`
- Fix Todo host proof, Skill reuse evidence, Mixed GUI timeout root cause (no timeout-only patch), Delegate functional+exit, completion/recovery matrix
- Verify: Control E2E; live L (+C/F if approved); GUI vs Headless contrast; preserve Clarify 5/5
- Deliver: `wave18-hotfix-agent-reliability-report.md`, `stage-04-handoff.md`

### S05 — Hermes parity — **PARTIAL** (2026-11-30)

- Depends on: 01~04
- Prompt: `docs/prompts/wave18-hotfix/05_HF_Hermes_Parity.md`
- [x] Re-aggregate 202-row CSV; fix Kanban 15↔14 / T18 symbol mismatch; link required product paths; no mass reimplementation; no :8642 product dependency
- Deliver: updated `wave18-hermes-parity-matrix.csv`, `wave18-hotfix-parity-report.md`, `wave18-hotfix-stage-05-handoff.md`, `.tmp/wave18-hotfix/05/`
- Result: **PARTIAL** (live PASS 5/202; GUI Mixed residual remains for 06). Do not auto-start S06.

### S06 — Product regression & impl handoff — **HOTFIX PARTIAL** (2026-11-30)

- Depends on: 01~05
- Prompt: `docs/prompts/wave18-hotfix/06_HF_Product_Regression.md`
- [x] full pytest **1431P/3S**; FPR contracts+live; validate native/mcp/mixed/gateway; owned lifecycle; GUI Mixed 2/2; CLEAN-OS BLOCKED (no VM)
- Residual: process_approval_gui AV; ide/installer UNVERIFIED; Routine/Delegate live×10; Cloud C/F
- Status word: **HOTFIX PARTIAL** (not READY; not Wave2 GO)
- Deliver: implementation-report, verification-handoff, `stage-06-handoff.md`, `.tmp/wave18-hotfix/06/`
- **Do not auto-start S07**

### S07 — Independent recert (new Agent session)

- Depends on: 06 READY or honest PARTIAL
- Prompt: `docs/prompts/wave18-hotfix/07_RV_Independent_Recertification.md`
- RV-00…07; product bugs return to owning HF stage; progress in `wave18-hotfix-rv-progress.md`
- Only stage that may declare WAVE2 / PRODUCTION GO|CONDITIONAL GO|NO-GO

## Collision / Windows constraints

- Qt slot abort `0xC0000409` / AV `0xC0000005` — follow project qt-slot-abort rules; no fake `os._exit(0)`
- Frameless `QFileDialog` parent=None; no CREATE_NO_WINDOW on emulator GUI
- Do not reset/checkout user changes; no commit/push unless user asks
- Subagents: split **read** investigations; serialize writes; main agent re-runs checks

## Cloud approval gate

Stage 01 records C/F preflight. If free quota or paid scope is unclear, **stop before live C/F traffic** and ask the user. Local L + Control proceed.

## Session handoff rule

Every 01~06 start reads: Master, execution-plan, prior handoff, tracker, live `git` state. End with: results, file list, source fingerprint (per-file SHA-256 of touched sources/tests/config — not reports), P0/P1/P2, open/BLOCKED, next dependency, commands, evidence paths. PASS must be explicit; else say so.

## Next action

새 Cursor Agent 채팅에서:

> `docs/prompts/wave18-hotfix/00_MASTER_Common_Contract.md`, `docs/code-review/wave18-hotfix-execution-plan.md`, `docs/code-review/wave18-hotfix-verification-contract.md`를 읽고, `docs/prompts/wave18-hotfix/01_HF_Baseline_And_Environment.md`의 해당 단계만 수행해. 다음 단계는 자동 실행하지 마.
