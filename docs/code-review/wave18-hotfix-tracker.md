# Wave 1.8 Hotfix Tracker

| 항목 | 내용 |
|---|---|
| 문서 번호 | IRIS-W18-HF-TRACKER |
| 시작일 | 2026-11-30 |
| HEAD (start) | `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` |
| Contract | `wave18-hotfix-verification-contract.md` v1 frozen |
| Plan | `wave18-hotfix-execution-plan.md` |

## Stage progress

| Stage | Status | Handoff | Notes |
|---|---|---|---|
| 00 Master + Plan | DONE | plan + contract on disk | no code |
| 01 Baseline & Env | **PASS** (cloud live deferred) | `wave18-hotfix-stage-01-handoff.md` | TTS harness fixed; pytest 1413P/3S |
| **02 Lifecycle Qt** | **PARTIAL** | `wave18-hotfix-stage-02-handoff.md` | teardown 10/10 product; live matrix incomplete |
| **03 Context Provider** | **PASS** | `wave18-hotfix-stage-03-handoff.md` | layers honesty; `/api/ps` 4096; Cloud C/F deferred |
| **04 Agent Reliability** | **PARTIAL** | `wave18-hotfix-stage-04-handoff.md` | Todo+Skill PASS; GUI Mixed residual; Headless Mixed PASS |
| **05 Hermes Parity** | **PARTIAL** | `wave18-hotfix-stage-05-handoff.md` | CSV re-agg; Kanban 14; T18 symbols; PASS 5 (Skill+Todo); live parity ≈2.5%; no :8642; no Wave2 GO |
| **06 Product Regression** | **HOTFIX PARTIAL** | `wave18-hotfix-stage-06-handoff.md` | pytest 1431P/3S; GUI Mixed PASS; CLEAN-OS BLOCKED; approval GUI AV |
| 07 Independent Recert | **COMPLETE — NO-GO** | `wave18-hotfix-final-verdict.md` | Independent 1431P/3S, FPR 24P/1U; Track A and live lifecycle incomplete, clean OS BLOCKED. |

## Defect board

| ID | Stage | State | Classification | Evidence |
|---|---|---|---|---|
| D-W18-PYTEST-TTS-HF | 01 | **PASS** | TEST_HARNESS_DEFECT | `.tmp/wave18-hotfix/01/` |
| D-W18-TODO-HOST-PROOF | 04 | **PASS** | IMPLEMENTATION_DEFECT (compact hid get_state) | `.tmp/wave18-hotfix/04/` todo-live 3/3 |
| D-W18-CONTEXT-EFFECTIVE | 03 | **PASS** | IMPLEMENTATION_DEFECT (GUI advertised-as-usable) | `.tmp/wave18-hotfix/03/` |
| D-W18-MEMORY-SIP-AV | 02 | **PASS** (exit) | IMPLEMENTATION_DEFECT | product 10/10 + live-memory-recheck-v2 10/10 (monitor PrintWindow stop) |
| D-W18-ROUTINE-TEARDOWN-AV | 02 | **PARTIAL** | IMPLEMENTATION_DEFECT | product-close 10/10; live routine ×10 UNVERIFIED |
| D-W18-DELEGATE-LIVE | 02/04 | **PARTIAL** | MIXED_CAUSE | exit hardened; functional pytest OK; live exit×10 UNVERIFIED |
| D-W18-SKILL-REUSE | 04 | **PASS** | IMPLEMENTATION_DEFECT (list leak + view/gate) | skill-lifecycle-pass.json |
| D-W18-GUI-TOOLS-MIXED | 04/06 | **PASS** | IMPLEMENTATION_DEFECT (compact identity gate) | `.tmp/wave18-hotfix/06/gui-mixed/` 2/2 |
| D-W18-CLEAN-OS | 06/07 | **BLOCKED** | ENVIRONMENT_DEFECT | no VM; Setup.exe absent |

The defect board above records **implementation-stage** states. Independent RV-07 certification states are in `wave18-hotfix-independent-verification.md`: TTS-HF closed for the current contract; Todo, Context, Memory, Routine, Delegate, Skill and GUI Mixed partial at the full frozen Gate level; CLEAN-OS blocked. RV-07 found `dist/IRIS-Setup.exe`, but its hash is pre-Hotfix. These stricter states and the corrected artifact inventory do not erase the earlier implementation observations.

## Model cohort (01)

| Cohort | Status |
|---|---|
| Control | READY |
| L `gpt-oss:20b` | READY (Ollama) |
| C `openai/gpt-oss-20b` | BLOCKED (not in NVIDIA catalog) |
| F `nvidia/nemotron-3-ultra-550b-a55b` | BLOCKED_PENDING_USER_APPROVAL |

The cohort table records Stage 01. In RV-07 the user authorized the free NVIDIA endpoint: F preflight and Engine Native 1/1, Mixed 2/2 passed; C remained catalog-BLOCKED. The limited F sample is not full cohort certification.

## Update log

| When | What |
|---|---|
| 2026-11-30 | Tracker created at stage 01 exit. TTS PASS. Next = 02 only after user starts new session. |
| 2026-11-30 | Stage 02 PARTIAL: lifecycle + audio + WebEngine + **UnifiedMonitor.stop**; product 10/10; live memory v2 10/10. Routine/Delegate live ×10 open. Next = 03 only after user starts. |
| 2026-11-30 | Stage 03 PASS: `ContextWindowLayers` + GUI safe budget; live `/v1`→ps 4096; unittest 20 + foundation 2. Next = 04 only after user starts. |
| 2026-11-30 | Stage 04 PARTIAL: compact get_state + skill.view gate/normalize + list non-leak. Todo 3/3 + Skill lifecycle PASS. Headless Mixed 2/2. GUI Mixed residual. Next = 05 only after user starts. |
| 2026-11-30 | Stage 05 PARTIAL: matrix re-agg; Kanban 15→14; T18 voice.synthesize/play/tts_status; evidence links; PASS5/PARTIAL13; UNVERIFIED74 buckets; product guards ok. Next = 06 only after user starts. |
| 2026-11-30 | Stage 06 HOTFIX PARTIAL: pytest 1431P/3S; GUI Mixed PASS; deferred=False drain + waits surfaces keepalive; FPR approval GUI AV residual; CLEAN-OS BLOCKED. Next = 07 only after user starts. |
| 2026-11-30 | Stage 07 independently completed under fixed contract: Wave 2 NO-GO / release NO-GO. Free Nemotron preflight and Engine sample PASS; full pytest green; FPR 24P/1U. Existing Setup found but pre-Hotfix; no clean VM. See independent verdict and bounded return queue. |
