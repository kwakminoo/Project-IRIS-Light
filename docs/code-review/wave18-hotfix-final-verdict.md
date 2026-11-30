# Wave 1.8 Hotfix — Final independent verdict

WAVE 2 DEVELOPMENT ENTRY: **NO-GO**

PRODUCTION RELEASE & MIGRATION: **NO-GO**

This verdict applies to HEAD `fed0c882c6e363d3fb4576f1e47995ca20af6ecf` plus the dirty source recorded in `.tmp/wave18-hotfix-verification/rv-00/source-fingerprint.json`. The current source is materially better than the previous Wave 1.8 verdict: full pytest is green, local tool use works, free Nemotron can call through the IRIS Engine, and the sampled GUI approval path repeats cleanly. The frozen entry criteria still require evidence that is absent. No Gate is silently waived or moved to release-only.

## Decision reasons

1. **Track A is incomplete (foundational P1 evidence gap).** The required scripted responses have not been injected exclusively at the model boundary for an end-to-end Engine → Policy/Approval → Tool → Host Evidence → GUI/DB normal and negative matrix. The 47 focused passes and FPR checks are useful, but their injection/mock level differs. A model's live success cannot close this contract.
2. **Todo/Delegate attribution and lifecycle are unresolved (foundational P1).** Local GUI Todo completed 4/5 and Delegate 3/5; invalid arguments were safely rejected, and no duplicate side effect was observed. The six frozen conditions for `MODEL_LIMITATION` are not all proven. Current RV has only Memory 1, Routine 1 and Delegate 5 live fresh-process attempts, below the ten each required for intermittent crash closure. MainWindow close 10/10 and approval GUI 5/5 are different workloads.
3. **Required certification environment is incomplete.** FPR IDE product Control is UNVERIFIED; no clean Windows VM or current-source Setup run. The present Setup is pre-Hotfix. The Common Contract treats clean OS as a development Gate until the user explicitly changes it. Optional Cloud20B catalog absence is recorded separately and is not itself the NO-GO cause.
4. **Final defect Gate fails.** Required A/C statuses remain PARTIAL/UNVERIFIED/BLOCKED. No P0 or confirmed unsafe side effect was observed, but the absence of observed harm in small samples is not full certification.

## Measured facts and classification

| Item | Current measurement | Meaning |
|---|---|---|
| Full suite | 1431 passed / 3 skipped / 4 warnings, exit 0 | Compatibility regression baseline green. Skips: native OLE visible desktop; installed Qwen TTS signature requires `.venv-voice`; opt-in live Gateway test requires `IRIS_WAVE17_LIVE=1`. |
| FPR-13 full | 24 PASS / 1 UNVERIFIED / 0 FAIL | IDE product Control unverified; isolated installer lifecycle L6 PASS does not replace clean Windows Setup. |
| Local `gpt-oss:20b` | Native/MCP/Mixed 10/10 each; Todo 4/5, Clarify 5/5, Delegate 3/5 | Basic supported live behavior exists. Failed Todo/Delegate attempts retained as UNRESOLVED, not proven model limits. |
| NVIDIA Cloud20B | 0 attempts, BLOCKED | `openai/gpt-oss-20b` absent from account's queried 30-model catalog; no substitute used. |
| NVIDIA Nemotron 550B | Free preflight HTTP 200; IRIS Engine Native 1/1, corrected Mixed 2/2 | Supports a real free cloud provider path; small synthetic sample, no GUI/full comparison. Four initial Mixed harness failures retained and diagnosed. |
| Lifecycle | MainWindow close 10/10; current GUI Memory 1/1, Routine 1/1, Mixed 1/1; Delegate 3/5; approval GUI 5/5 repeat | No native crash seen in current sample; historical intermittent AV/abort not fully closed. |
| Hermes | 202 classified, status PASS5/PARTIAL13/UNVERIFIED184 | Classification and PIN verified; essential live parity unresolved. |

## Bounded return queue

Only these blockers should return to implementation/verification stages; this is not a request to rebuild Wave 1.8.

| ID / severity | Gate; owner stage | Reproduce; expected versus actual | Likely area / next proof |
|---|---|---|---|
| HF07-A-E2E / **P1 certification** | 01, 06, 15; HF06 test wiring, RV07 recert | `rv-01/focused-pytest.log` passes but no model-boundary scripted product E2E exists. Expected normal+negative path through GUI/DB and safe failure; actual L2/L3 only. | `iris/engine/runtime.py`, provider adapter, existing `tests/test_wave18_host_evidence.py`; add the smallest boundary fixture and independently run fixed cases. No product change unless a red check exposes one. |
| HF04-ORCH-ATTR / **P1 unresolved** | 06, 10, 15; HF04 | `rv-02/live/todo/attempt-01` and Delegate attempts 2/5: expected grounded completion after valid actions or honest safe failure; actual Todo exact-proof harness failure and safely rejected Delegate arguments. | Inspect actual prompt/schema/raw trace and `iris/ui/control_actions/delegate.py`, `iris/runtime/turn_todo.py`; run exact-task Track A, matched live control and six-condition attribution. Fix only verified product cause; otherwise hand model behavior to U09. |
| HF02-LIVE-EXIT / **P1 certification** | 03, 11, 14; HF02 | `rv-03` has live Memory/Routine 1 each and `rv-02` Delegate 5. Expected 10 fresh live exits each with exit0/no owned child leak; actual sample below contract. | `iris/ui/window/lifecycle_close.py`, `iris/ui/window/main_window.py` and existing live harness; run remaining fresh processes and interruption matrix, preserving first crash if one recurs. |
| HF06-IDE / **P1 certification** | 12, 15; HF06 | FPR `ide_product_control` UNVERIFIED because isolated running product home/IDE unavailable. Expected installed IDE Control API workflow PASS; actual no product run. | `iris/ui/_check_local_vibe_smoke.py`; provision isolated product profile and rerun, retaining auth/approval evidence. |
| HF06-CLEAN-OS / **P1 environment blocker** | 14, 15; HF06 + RV07 | `dist/IRIS-Setup.exe` is old; no clean Windows VM. Expected current-source Setup install/first run/update/rollback and data-preservation evidence; actual isolated L6 only. | Package current fingerprint, provision clean VM, verify artifact hash and installer flow. Do not install or migrate real user data in this certification. |
| HF05-PARITY / **P2 audit** | 05, 13; HF05 | `rv-04/parity-tally.json`: 184 status-UNVERIFIED, including seven W18 investigation rows. Expected evidence-backed essentiality and caller mapping; actual classification only. | Investigate only essential W18 rows and capability callers; defer optional rows with explicit rationale, without mass implementation. |

The approval GUI's Stage 06 AV is still on the watch list; the independent FPR run and five repeats all passed, so there is no new reproduced crash to repair blindly. Any repeat failure should be returned to HF02/HF06 with process dump and exact source fingerprint.

## Re-certification boundary

Return with current-source evidence for the queue, recheck the source fingerprint, rerun affected focused/core checks and actual local-model turns, and rerun the 15 Gates. No Wave 2 implementation, public release, signing, real migration, commit or push was performed. The separate `wave18-hotfix-wave2-handoff.md` preserves the U07–U11 scope for after entry approval.
