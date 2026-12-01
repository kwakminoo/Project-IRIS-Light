# Wave 2 handoff — entry withheld

Date: 2026-12-01 KST. **Wave 2 development entry: NO-GO.** This is an evidence handoff, not authorization to start U07–U11, commit, push, release or migrate. The inherited Common Contract still makes clean Windows certification a development entry condition.

## Source and preserved evidence

HEAD `ef303f97553b8c45991a14cf8add35d4cf7d8706` on `main`, with the inherited Stage 01/02 uncommitted product/test edits. [Final fingerprint](final-source-fingerprint.json) matches all 1,031 Stage 03 source inputs. The current-source Setup artifact hash is `105F3FF3EF23C099400360F9AF1B75DE4E36BDB7647F52425FA280B64DC397AF`. Do not use the stale root `dist/IRIS-Setup.exe` as Hotfix 2 proof. Independent raw logs and results are under `.tmp/wave18-hotfix2/stage-04/`; Stage 01–03 logs remain under their named directories.

Current independent checks: startup normal relaunch 10/10; abnormal recovery/relaunch 5/5; synthetic DB integrity `ok`; full pytest 1459 passed/3 skipped/exit 0; focused Provider/startup/lifecycle 50 passed; media focused 137 passed; FPR-13 24 PASS/1 UNVERIFIED/0 FAIL/exit 0; live L core Native/MCP/Mixed/Shell 4/4; live F core 3/4 exact with real Host MCP call but final formatting mismatch. Fresh L GUI Todo, Clarify, Delegate, actual Routine and Memory feature/lifecycle attempts passed 1/1 each; Skill registry lifecycle 13/13 and autonomous view 1/1 passed. Fresh Gateway restart/Gateway-MCP/MCP timeout probes all exited 0. Separate IDE GUI functional smoke printed 9/9 and then exited `0xC0000409`. These independent samples do not replace Stage 02's required repeated cohorts.

## Entry blockers to resolve before a new gate decision

1. Reproduced IDE native close failure: obtain a dump, prove and repair the exact teardown cause, then repeat IDE Product Control with human approve/deny and reconnect.
2. Clean Windows Setup lifecycle: provide a disposable VM/approved test PC, then exercise install, launch, duplicate/abnormal recovery, upgrade/rollback, data preservation, uninstall/reinstall and owned cleanup against the hashed current artifact.
3. Complete Track A GUI/DB deterministic E2E beyond the simplified Provider-boundary harness, including negative and prior Todo/Delegate/F MCP exact cases. Maintain original criteria and raw failure logs.
4. Resolve the intermittent historical post-summary AV with native evidence or sufficient targeted non-reproduction and accepted attribution. Finish live context, media, Hermes seven investigation rows and interruption/cross-process matrix.

The earlier Wave 2 handoff and the 15-Gate contract were read and retained. [Final gate table](final-gate-results.md), [defect table](final-defect-status.md), [model comparison](final-model-comparison.md), and [bounded repair queue](final-verdict.md) are the current decision index. A later independent certification must take a new source fingerprint after repairs and apply the same Wave 2 and release standards separately. No Stage 05 or Wave 2 implementation was started here.
