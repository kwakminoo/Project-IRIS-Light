# Stage 01 — startup results

## Execution and counts

Environment and source baseline: `.tmp/wave18-hotfix2/stage-01/baseline.json`; changed-source hashes: `.tmp/wave18-hotfix2/stage-01/final-fingerprint.json`. Windows 10.0.26200, Python 3.13.7, Qt 6.11.0, Ollama 0.40.15; HEAD remained `ef303f97553b8c45991a14cf8add35d4cf7d8706`.

Commands: `git status --short`, `git rev-parse HEAD`, `Get-CimInstance Win32_Process`, selective `psutil.Process(...).environ()`, authenticated local `/health`, Win32 `EnumWindows`, `Get-FileHash`, `.venv\Scripts\python.exe -m pytest -q tests/test_gui_singleton_recovery.py tests/test_launcher_failure_report.py --tb=line`, `.venv\Scripts\python.exe -m pytest -q tests --tb=line`, `.venv\Scripts\python.exe .tmp/wave18-hotfix2/stage-01/full_gui_relaunch.py`, `.venv\Scripts\python.exe .tmp/wave18-hotfix2/stage-01/full_gui_abnormal_relaunch.py`, `git diff --check`. No unrelated process or data was terminated or reset.

| Scenario | Result | Evidence / limit |
| --- | --- | --- |
| S01 no running IRIS | PASS in isolated profile | Full `MainWindow` launched, became ready, acquired mutex. Entry-point elevation/launcher was not part of this run. |
| S02 live duplicate | PASS at guard level | Second child denied while isolated holder lived; real user PID 55272 also denied duplicate. |
| S03 normal exit → relaunch | PASS, GUI 10/10 plus guard 10/10 | Ten successive real `MainWindow` processes in the same isolated profile became ready, closed with exit 0, and reacquired the mutex. |
| S04 abnormal exit → relaunch | PASS, GUI 5/5 plus guard 5/5 | Five ready, test-owned GUI processes were killed by exact verified PID; a fresh GUI with the same profile became ready and exited 0 each time. |
| S05 stale lock / IPC | PASS for stale files | Stale PID and control files did not block mutex acquisition. Residual live IPC with no GUI not fully emulated. |
| S06 PID reuse | PASS for foreign PID record | Lock file containing another live PID did not acquire ownership. Exact OS PID reuse race not forced. |
| S07 Sidecar remains | PARTIAL | Before each abnormal kill, child PIDs were recorded; all recorded test-owned child PIDs were gone at the final check. Deliberately persistent orphan Sidecar was not created. |
| S08 repeated start/stop | PASS | Same GUI 10/10 sequence as S03. |
| S09 dev vs installed | UNVERIFIED | Existing installer is pre-Hotfix; no current-source installed binary or clean Windows environment. |
| S10 near-simultaneous launches | PASS at guard level | Two isolated contenders, exactly one mutex owner. |

The new activation tests cover authenticated `window.show`, false response for stale/foreign endpoint, and rejection when Win32 cannot find a visible owner window. Five new singleton tests plus the isolated launcher regression passed (focused startup/launcher command: **9 passed**). Full GUI evidence is `.tmp/wave18-hotfix2/stage-01/{full-gui-relaunch.log,product-close-exits.json,full-gui-abnormal.log,full-gui-abnormal-results.json}`. The GUI harness uses real `MainWindow`, Qt, lifecycle close, and mutex, with first-install warmup/update/toast startup tasks disabled for isolation. It does not exercise the exact packaged executable or entry-point elevation path. Thus the complete Startup gate is **PARTIAL** despite the 10/10 and 5/5 GUI loops.

## Current user impact

At final observation, PID 55272 still ran under the user account with an offscreen Qt platform and held the profile's singleton mutex. Source changes cannot retroactively replace that running process. Starting IRIS again against the same profile will still encounter a real owner; the new source reports that the window could not be restored and gives recovery guidance. The user should identify that exact process, inspect for unsaved work, and close it using their chosen safe method or restart Windows, then launch the **source** version again. We did not close it. Do not delete `iris_gui.lock` or `control_token` to recover: neither releases a live mutex and both may affect a running instance.

## Risks and handoff

- Packaged/entry-point GUI launch, tray restoration, PID reuse race, deliberately orphaned Sidecar, installed/development coexistence, and current-source installer remain unverified.
- The PID-based visible-window check proves a native window is visible, but cannot guarantee it is foregrounded or interactable; a manual desktop check is needed.
- Stage 02 should use isolated profiles and should first confirm the user-profile offscreen process has been handled by its owner. It must keep Track A, B and C separate.
