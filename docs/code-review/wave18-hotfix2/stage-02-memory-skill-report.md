# Stage 02 — Memory and Skill product-path report

Date: 2026-12-01 KST. Baseline HEAD `ef303f97553b8c45991a14cf8add35d4cf7d8706`; initial Stage 01 hashes matched (`.tmp/wave18-hotfix2/stage-02/baseline.json`). All fixtures used fresh synthetic profiles and isolated DBs. No user Memory, Wiki or Skill was changed.

## Memory: actual GUI + local-model path

Command: `PYTHONPATH=<repo> .venv\Scripts\python.exe .tmp/wave18-hotfix2/stage-02/run_gui_attempts.py memory 10`. The runner copied `scripts/validate_wave17.py` into temporary attempt scripts, with isolated output and singleton observation. Each attempt created a new native GUI process and let `gpt-oss:20b` choose tools autonomously. Host approval and real `memory.save/search/update/delete` actions, DB persistence, new chat sessions and Wiki file hashing remained on the product path.

| Check per independent attempt | Result |
| --- | ---: |
| Save approved user fact / persisted row | 10/10 |
| Recall in a new conversation | 10/10 |
| Update by returned id and revision | 10/10 |
| Display the one row in Settings | 10/10 |
| Delete by id and latest revision | 10/10 |
| No recall after deletion | 10/10 |
| Wiki note unchanged | 10/10 |
| Feature proof PASS | **10/10** |
| Process Exit 0, DB `quick_check=ok`, no started Sidecar alive, new-process singleton reacquisition | **10/10 each** |

Mean/median process end-to-end latency: **346.187 / 341.956 s**. Per-attempt proofs and raw Host logs: `.tmp/wave18-hotfix2/stage-02/gui/memory/attempt-*/{attempt.json,gui-chat.json,profile/engine.log}`; summary `gui/memory/summary.json`. This is real feature execution, not an open/close count. The test checks a fresh conversation in the same GUI process; cross-process recall after a save *without* the later delete remains unverified. Invalid/sensitive save, unauthorized context, stale revision and failure integrity have supporting actual-store/registry checks in `tests/test_wave17_memory.py` (included in the 100-test focused suite); adversarial live-model GUI requests for every invalid case remain unverified.

## Skill: real ActionRegistry and model path

Command: `PYTHONPATH=<repo> .venv\Scripts\python.exe .tmp/wave18-hotfix2/stage-02/skill_product_probe.py`. The actual Skill registry in a temporary root passed **13/13** checks: create, list, exact view, reject `../other` resource, disable, hide inactive view, hide inactive list, enable, update, view revised text for reuse, remove, hide deleted view, preserve an archive. Evidence: `.tmp/wave18-hotfix2/stage-02/skill-product-probe.json`. This is tool-level product execution, not a live model claim.

A separate local-model/Engine/Sidecar probe with `tool_choice: auto` exposed a real false negative. `skill-live-simple/result.json` has `skill.view` Host success and an exact code copied from the longer `SKILL.md`, yet the old Engine returned `COMPLETION_UNVERIFIED` because it required the entire file body in the final answer. A new regression failed first (`skill-host-evidence-red.log`). The minimal `iris/engine/runtime.py` change accepts a sufficiently long exact **source excerpt** while still requiring successful `skill.view` and rejecting text absent from the source. Post-fix focused tests: **38 passed**. Provider-boundary E2E with the real registry and actual tool execution: **2/2**, exact code PASS and fabricated code rejected (`skill-provider-e2e.log`). A new autonomous local-model turn with an explicit code-only prompt invoked `skill.list` and `skill.view`, returned the exact code and `TurnFinished` (`skill-live-after-fix-strict/result.json`).

Model formatting remains separate from that product fix. Three earlier valid Skill turns and the first post-fix original-prompt turn still failed exact completion when the model changed marker bytes (U+2011 hyphens) or added commentary/Markdown; all failures are preserved under `skill-live*/`. The first two ad hoc Skill runs failed before a valid Host tool because the temporary surface lacked a bound invoker; they are `TEST_HARNESS_DEFECT`, not model attempts. Neither changed marker bytes nor a fabricated answer is counted as a verified exact result.

## Limits and handoff

The product completion rule checks literal grounding in the Skill source; it does not certify semantic relevance of every extracted phrase. The live task checker verified the intended synthetic marker separately. Skill creation/update/delete/reuse were actual registry actions but were not all autonomously selected by a model; the model-level proof covers list/view of a created skill. Cross-process Skill reuse and every invalid model request remain to be tested. Keep these as PARTIAL rather than expanding the PASS denominator.

Source fingerprint and regression details are in the Stage 02 handoff. Stage 03 should independently verify disabled Skill exposure and exact excerpt behavior through installed GUI and test a new-session Memory recall before deletion in a fresh process. Stage 03 was not run here.
