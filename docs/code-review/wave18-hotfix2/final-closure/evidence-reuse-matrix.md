# Evidence reuse matrix

Reference source: prior `../final-source-fingerprint.json` (1,031 inputs; historical aggregate `e505c2875f39dd75a20fd310dbe3a69e17c1c2546f6fa0a7cd12c7f208430209`). Current source: `final-source-fingerprint.json`. Environment remains Windows/Python 3.13.7 with the same local model ID, but source and approval/history/close dependencies changed. A historical PASS is not a current PASS.

| Function / test | Earlier result | Classification | Reason and fresh action |
| --- | --- | --- | --- |
| Full pytest | 1459P/3S, exit 0; prior one post-summary AV | REVERIFY_SHARED_DEPENDENCY | Current first-party run: 1479P/3S, exit 0; packaged compatibility remains open. |
| FPR-13 | 24 PASS/1 UNVERIFIED | REVERIFY_CHANGED | Reuse unaffected component evidence; rerun affected process/IDE product paths. |
| Local matched 55 cases | L 55/55 exact | REVERIFY_SHARED_DEPENDENCY | Eight current diagnostic slots run, with seven feature successes and one explicit over-limit rejection; prior 55 is historical. |
| Nemotron matched 55 cases | F 43/55 exact | REVERIFY_PREVIOUS_FAILURE | Five current slots run: MCP exact 2/3, Todo complete 1/2; attribution remains open. |
| Cloud GPT-OSS | zero attempts, exact ID absent from prior free catalog | MISSING_EVIDENCE | Current approved free catalog also lacks the exact ID: `ENVIRONMENT_BLOCKED`; no substitute. |
| Memory | 10/10 lifecycle | REUSE_VALID for unaffected Memory semantics; REVERIFY_SHARED_DEPENDENCY for close | No Memory code change, but shared shutdown changed. |
| Routine | 10/10 lifecycle, 6/10 exact | REVERIFY_PREVIOUS_FAILURE | Current local GUI Routine CRUD, execution, and final native exit passed 1/1; historical deviation attribution remains open. |
| Delegate | 10/10 eventual feature/lifecycle | REVERIFY_PREVIOUS_FAILURE | Current local GUI Delegate passed 1/1; historical aggregate cause remains open. |
| GUI Mixed | 10/10 lifecycle | REVERIFY_SHARED_DEPENDENCY | Engine and close changed. |
| Skill registry | 13/13 | REUSE_VALID for registry behavior | Registry unchanged; no claim of new GUI E2E. |
| IDE product | 9/9 actions, native `0xC0000409` close | REVERIFY_PREVIOUS_FAILURE | Reproduced before repair; ten post-fix functional close attempts required. |
| Seven Hermes essential rows | prior Stage 03 PARTIAL/UNVERIFIED | REVERIFY_PREVIOUS_FAILURE | Caller/policy/evidence mapping required; no silent PASS. |
| Clean Windows install | unavailable | DEFERRED_RELEASE | Contract amendment moves it to release/migration gate; still untested. |
| Wave 2/3 research features | out of scope | DEFERRED_FUTURE_WAVE | No implementation or certification attempted. |
