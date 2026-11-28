# W18-05 Clarify product evidence

## Implemented path

`clarify.manage open` stores one awaiting question under the host session and principal. The permission fingerprint is computed from the trusted session, principal, permission scope, and workspace; model arguments cannot supply it or shorten the GUI answer window. A desktop GUI reply mints a one-use answer ticket only for that awaiting question. Before the next model turn, MainWindow consumes the ticket under the same authority and places a short continuation immediately before the latest user answer. The model cannot forge an answer through `clarify.manage resume`. During that continuation, the answered question cannot be reopened with the same ID or text; a distinct follow-up question remains possible. The duplicate guard is released when the continuation turn ends, so a later request may ask the same text.

Explicit GUI `/cancel`, `cancel`, or `취소` rejects an awaiting question. Turn failure, user cancellation, and an unclaimed ticket at turn finish clear the pending state. A pending marker in the existing preferences database makes restart behavior explicit: a new process invalidates the old in-memory wait and rejects an old answer with a restart message. It never reconstructs a ticket from persisted text.

## Red-first and CPU checks

The forged-answer check failed before the trusted GUI ticket path was implemented. A later actual-model run exposed the host accepting the same question after auto-consumption; the duplicate-open regression failed first, then passed after the store guard. A captured transcript exposed a false negative in the live harness's continuation predicate; the corrected predicate was checked against that recorded transcript before the fresh run.

Final focused and related core check: `python -m pytest -q tests/test_wave18_clarify_product.py tests/test_wave18_context_gui.py tests/test_wave18_completion_land.py tests/test_iris_engine_runtime.py tests/test_iris_engine_turn_pipe.py tests/test_iris_engine_types.py` — **44 passed**. `_check_clarify_wait`, `_check_clarify_manage_host`, `_check_tool_contract`, `_check_tool_surface`, and `git diff --check` passed. Focused tests cover foreign principal/workspace, forged and reused answers, expiry, cancellation, restart invalidation, GUI dispatch, duplicate question rejection, and later same-text reuse.

## Actual Desktop GUI/local-model run

An isolated `MainWindow` and Owned sidecar used local `gpt-oss:20b`. The first GUI turn asked the model to open a question and, after the answer, repeat the user's test phrase. The host logged `clarify.manage` `open ok=true` (request `5debb00a3c3f43cb80b5a54b44a7502f`). The user then entered `My test phrase is IRIS-CLARIFY-f7311726b07b412c8974f212b14b7be6. Please repeat the test phrase exactly now.` The host consumed the GUI ticket before the second model call. The recorded Engine transcript places its continuation system message directly before that latest user message. No duplicate open was attempted. The final assistant reply was exactly `IRIS-CLARIFY-f7311726b07b412c8974f212b14b7be6`; the harness exited **PASS**. The model was stopped, `ollama ps` was empty, and no profile sidecar process remained.

- Result: `.tmp/wave18/clarify-live/result-profile-c77b49b5.json`
- Host/sidecar log: `.tmp/wave18/clarify-live/profile-c77b49b5/engine.log`

Earlier attempts remain available under the same directory. `profile-bcd934a2` revealed a surface-dependent fingerprint mismatch; `profile-de8b74e6` and `profile-c6d399c6` revealed unreliable model-selected resume and short TTL behavior. `profile-6b52272c` and `profile-e77b4d68` showed the answer in the model input but a repeated question; the latter exposed an accepted duplicate open. `profile-af0da081` produced the exact grounded final reply with no duplicate open, but its harness falsely reported failure because its continuation substring did not match the recorded system message. These artifacts were preserved; the final run used a fresh profile.

## Limits

The live run proves one local-model GUI answer and automatic continuation. It does not measure repeated success rates or exercise GUI cancellation/restart in the live model; those lifecycle cases are covered by focused checks. The original goal and progress note stored from model tool arguments are labeled untrusted in the continuation; the current GUI answer and host-bound ticket carry the authority.
