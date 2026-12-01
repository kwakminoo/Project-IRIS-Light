# Stage 03 — FPR-13 current-source replay

Date: 2026-12-01 KST. Command: `.venv\Scripts\python.exe -m iris.system._check_fpr13_runner --include-live --include-gui --include-lifecycle --out-dir .tmp/wave18-hotfix2/stage-03/fpr13-full`. Result: **24 PASS / 1 UNVERIFIED / 0 FAIL / 0 BLOCKED**, runner exit 0, 25 original scenarios unchanged. Source fingerprint: `.tmp/wave18-hotfix2/stage-03/source-fingerprint.json`. Raw `results.json`, `results.md`, and each scenario log are in `.tmp/wave18-hotfix2/stage-03/fpr13-full/`.

| Layer | PASS | UNVERIFIED | Scope |
| --- | ---: | ---: | --- |
| L1 | 1 | 0 | Model picker roster |
| L2 | 17 | 0 | Native tool, policy, approval, runtime and UI contracts |
| L3 | 2 | 0 | Actual local-model hello and approved Shell action |
| Diagnostic | 1 | 0 | Startup doctor |
| L4 | 0 | 1 | Installed IDE Product Control |
| L5 | 2 | 0 | Wiki/Browser GUI and GUI process approval |
| L6 | 1 | 0 | Isolated Owned engine install/update/recovery |

Native Tool, MCP/Gateway-related contracts, GUI process approval **and denial**, Product lifecycle, runtime independence, installer engine lifecycle, and security/permissions retained their original pass criteria. The local model was actually called for `l01_general_chat` and `l04_shell_model`; fixture approval is not counted as human approval. The FPR IDE scenario remained UNVERIFIED because its `--product-home` precondition was not satisfied in that 25-scenario invocation. A separate actual isolated IRIS IDE smoke completed 9/9 functional actions but had a reproducible post-close Windows abort; see `stage-03-ide-control.md`. It does **not** upgrade the FPR IDE row to PASS. The runner's exit 0 means no executed scenario failed; it does not mean all 25 were verified.

No existing tests were deleted, skipped, or relaxed. Stage 01 startup and Stage 02 lifecycle regressions are separately covered by the final core pytest replay and the IDE shutdown observation in the handoff.
