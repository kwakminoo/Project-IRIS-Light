# W18-05 Todo product evidence

## Implemented path

`todo.manage` stores session tasks with dependencies and an explicit `expected_action`. A successful bound host tool result mints one opaque completion token only when exactly one task is `in_progress` and its expected action matches the executed canonical action. The token is tied to session and item, consumed once, and cannot be minted by `todo.manage` itself. The host includes it in the actual tool response; `todo.manage complete` verifies it before changing state. Failed, denied, unbound, ambiguous, or unrelated results produce no token. Active tasks are cancelled when the Engine turn is cancelled. Product sessions persist under the profile's `~/.iris-light/todos`; completed tokens remain in the saved audit row but are not reactivated on reload.

## Red-first and CPU checks

The initial product test failed because a successful bound result had no `todo_evidence`. The expected-action test failed before the field was added. A separate regression for the GUI context turn ID differing from the Engine protocol turn ID failed before removal of the redundant equality check. The real GUI run reproduced that latter failure before the fix.

Final focused and core check: `python -m pytest tests/test_wave18_todo_product.py tests/test_wave18_host_evidence.py tests/test_iris_engine_runtime.py tests/test_iris_engine_turn_pipe.py tests/test_iris_engine_agent_loop.py tests/test_iris_engine_types.py tests/test_wave17_control_surface.py -q` — **60 passed**. `_check_todo_manage_host`, `_check_turn_todo_host_attest`, and `_check_turn_todo_evidence` passed. `git diff --check` passed. CPU tests cover forged and reused tokens, foreign session/item, changed action, failed and ambiguous results, persisted reload, dependency release, and cancellation preserving completed work.

## Actual Desktop GUI/local-model run

An isolated product `MainWindow` and Owned sidecar used `gpt-oss:20b`, with a configured 64,000 context request. The model completed three short GUI turns: `todo_list upsert` (`in_progress`, `expected_action=get_state`), `get_state` (`ok=true`), and `todo_list complete` with the token from the actual host result. The model's second answer contained that exact token. The last answer reported `completed`; the session store had a completed row with token evidence, and a cache drop plus disk reload preserved the completed state. The harness exited **PASS** in 94.06 seconds. `ollama ps` was empty after stopping the model. This run establishes the observed runner path, not a general effective context length.

- Result: `.tmp/wave18/todo-live/result-profile-2be4ec8e.json`
- Engine/tool log: `.tmp/wave18/todo-live/profile-2be4ec8e/engine.log`
- Isolated session state: `.tmp/wave18/todo-live/profile-2be4ec8e/.iris-light/todos/`

Failed attempts remain recorded. `profile-4852973e` ended before model dispatch during concurrent Delegate type/runtime editing. `profile-70a8c9aa` stored the Todo, then the model called an invalid `todo_list` operation instead of the next requested tool and failed. `profile-0a275ef5` stored the Todo and executed `get_state` successfully, but an extra UI/Engine turn-ID equality check incorrectly suppressed the token; its failure drove the red regression and fix.

## Limits

The proof establishes that the matching host action succeeded; it does not establish that arbitrary natural-language Todo content was semantically satisfied. Only one `in_progress` item can receive evidence from a result. Restart restoration and cancellation were verified in focused checks; the live GUI run verified restart restoration but did not exercise a GUI stop/cancel flow. No side-effecting tool was replayed by Todo. The one-run model path does not measure repeated success rates.
