# Stage 03 — IDE Product Control

Date: 2026-12-01 KST. **PARTIAL / lifecycle FAIL.** Source: `.tmp/wave18-hotfix2/stage-03/source-fingerprint.json` (HEAD `ef303f97553b8c45991a14cf8add35d4cf7d8706`, dirty Stage 01/02 changes preserved). All IDE writes were to a generated `iris-vibe-smoke-*` workspace under a generated `iris-product-gui-*` profile. No user project was used.

## Environment and execution

`resolve_ide_exe` found installed Cursor at `C:\Users\kwakm\AppData\Local\Programs\cursor\Cursor.exe` and an available IRIS IDE runtime. It did not find a separate VS Code installation; `code.cmd` resolves inside Cursor. Thus VS Code product behavior is **ENVIRONMENT_BLOCKED**, while Cursor discovery is PASS. No Cursor workspace run was performed; installed Cursor presence is not IDE Control certification.

The FPR runner command `python -m iris.system._check_fpr13_runner --include-live --include-gui --include-lifecycle --out-dir .tmp/wave18-hotfix2/stage-03/fpr13-full` retained `ide_product_control=UNVERIFIED` because it requires an already running isolated product home and interactive approval. Supplemental actual `MainWindow` check: `.venv\Scripts\python.exe -m iris.ui._check_fpr_product_gui ide`. It created a real isolated product Control Surface and IRIS IDE window, selected the IRIS IDE Product Profile, and allowed only exact synthetic `gugudan.py` write/run actions with a test confirmation callback. The smoke reported **9/9 functional steps PASS** in `.tmp/wave17-ide-smoke/results.json`: open exact workspace; write visibly; edit; reopen; reject overwrite of dirty editor; save; write clean file; read exact file; execute in the IDE terminal (`exit_code=0`, output `9 x 9 = 81`). This is fixture approval, **not human approval**. `project.run` returned `confirmed=true`, an owned run ID and log path; an autonomous model Host Evidence turn through this IDE was not performed.

The process exited `-1073740791` (`0xC0000409`) **after** printing `[APP] main window destroyed`. The same unmodified command with `PYTHONFAULTHANDLER=1` reproduced the exit. Three diagnostic-only temporary variants (closing the IDE window before MainWindow close; releasing its WebEngine view before close; waiting two seconds after close) also reproduced it. A sixth run placed the same smoke inside the real `QApplication.exec()` loop and still aborted; a seventh disabled the IDE snap hook inside that real-loop probe and still aborted. Logs: `.tmp/wave18-hotfix2/stage-03/{ide-gui,ide-gui-repeat,ide-close-order-probe,ide-view-release-probe,ide-wait-after-close-probe,ide-real-loop-probe,ide-no-snap-hook-probe}.log`. The failure has no Python traceback; exact native teardown cause is **UNRESOLVED**, although the real-loop reproduction makes a simple missing-event-loop harness explanation unlikely. No speculative product edit was made. The 9/9 functional result does not certify normal exit, reconnect, or installer lifecycle.

## Requested controls

| Area | Result | Evidence / limit |
| --- | --- | --- |
| Installed IDE discovery, Product Profile, IDE Control API, command dispatch | PARTIAL | Actual isolated IRIS IDE 9/9 actions; Cursor installed, separate VS Code absent. |
| Authentication | PASS at L2; PARTIAL at product layer | FPR `control_http_contract` passes bearer checks; supplemental smoke used its isolated token. Unauthorized call against that same product instance was not captured. |
| Permission enforcement, approval and denial | PARTIAL | FPR request-approval, Shell gate and GUI process-approval contracts passed; IDE smoke denied dirty-buffer overwrite and used a fixture approval for write/run. A human IDE approve **and** deny pair remains unverified. |
| Host Evidence | PARTIAL | Action result and disk/terminal output were verified; no autonomous IDE model turn with Host Evidence was run. |
| Failure recovery, disconnect/reconnect | UNVERIFIED | Dirty-buffer denial was safe; IDE bridge disconnect/reconnect and same-profile relaunch after this crash were not proven. |
| Normal close | FAIL in this supplemental harness | Reproducible `0xC0000409` after 9 functional successes. |

Manual completion: on a disposable Windows profile, start current-source IRIS, select the IDE under test, open a temporary folder, inspect the real write/run approval card, approve once and deny once, verify the denied action has no side effect, close/reopen IDE and IRIS, and capture Control/API/Host Evidence and clean process exit. Use the current-source installer in an isolated Windows VM for installed-product acceptance. Preserve crash dumps/logs if the close failure repeats.
