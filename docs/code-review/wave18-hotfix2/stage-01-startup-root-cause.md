# Stage 01 — startup root cause (2026-11-30 KST)

## Baseline and evidence

- HEAD `ef303f97553b8c45991a14cf8add35d4cf7d8706`, branch `main`. At start, the only working-tree item was the new untracked Hotfix 2 Common Contract. See `.tmp/wave18-hotfix2/stage-01/baseline.json` for OS, Python, Qt, Ollama and 15 source hashes. Seven relevant baseline source/test hashes matched the earlier independent verification manifest; the earlier test result itself was not carried forward.
- Source launch: `python -m iris`; `IRIS_launcher.py` spawns the module and forwards command-line arguments. `dist/IRIS-Setup.exe` is the older pre-Hotfix artifact and cannot validate this source change. No clean installed-version comparison was possible.
- Read `AGENTS.md`, both Common Contracts, the six prior code-review documents named in the Hotfix 2 contract, entry point, launcher, singleton, `main_window.py`, `lifecycle_close.py`, `runtime.py`, `_sidecar_main.py`, control surface, and relevant tests before the fix.

## Observed incident

Windows process PID **55272**, owned by `PC1\kwakm`, started **18:14:35 KST**, was still alive at the final check. It was a repository `.venv\Scripts\python.exe -m iris -q tests -o addopts=` child of PID 44172, with sidecars PID 34600 and 18328 at first observation. Selective process environment inspection showed `QT_QPA_PLATFORM=offscreen` and `PYTEST_CURRENT_TEST=tests/test_launcher_failure_report.py::RunAndWatchTests::test_silent_death_is_surfaced_with_reason (call)`. The user-profile `iris_gui.lock` recorded PID 55272, and the authenticated loopback `/health` on port 8765 answered HTTP 200, `alive=true`, `booting=false`. Win32 window enumeration found only hidden top-level windows for that PID; no visible IRIS window. Subsequent launches in `boot_trace.log` acquired singleton `ok=False`. The lock file was a PID record, while the Windows named mutex was the actual live ownership token.

The launcher failure test built an empty fake app root, but the editable repository remained importable from the inherited Python environment. Its intended failing `python -m iris` instead launched the **real product** under offscreen Qt and did not clean that unexpected live child. This is the reproduced cause of the reported “already running” dialog. It is not evidence of a stale mutex or lock-file false positive, nor of a Sidecar/Worker shutdown regression. The original offscreen process remains live and holds the mutex; no user process was killed and no user file was deleted.

The old control action `window.show` returned a successful logical result while native Win32 enumeration still found no visible window. An authenticated action response alone therefore cannot prove that this particular offscreen window became usable.

## Minimal changes

1. `tests/test_launcher_failure_report.py`: the fake failure fixture now has its own `iris` package whose `__main__` raises `ModuleNotFoundError`. A red regression reproduced the import leak under the repository `PYTHONPATH`; the isolated fixture now fails as intended and cannot start another real IRIS.
2. `iris/system/gui_singleton.py`: duplicate launch asks the existing authenticated loopback control endpoint to invoke `window.show`, validates the response and, on Windows, verifies a visible native window for the lock-file PID. Failure leaves mutex and user data untouched.
3. `iris/__main__.py`: successful restoration exits quietly; failed restoration gives a specific Korean recovery message directing inspection of the existing process and unsaved work. It does not bypass singleton or force-release a lock.

The pre-fix startup check failed because `activate_existing_gui` was absent (`.tmp/wave18-hotfix2/stage-01/startup-red.log`). A later native-visibility check also failed before the Win32 verification was added (`startup-native-red.log`). The launcher fixture red check is at `launcher-fixture-red.log`. These are preserved first failures, not rewritten PASS records.

## Ownership and alternatives checked

Live PID plus mutex and authenticated control response establish a real instance. The lock file alone has no authority. An abandoned Windows mutex can be reacquired; a live holder remains exclusive. Isolated tests covered stale files and a foreign PID text record without deleting either. No QLocalServer/QLocalSocket guard or standalone lock-file deletion path is used. Sidecars were children of the live GUI, not separate singleton owners. Installed-versus-development simultaneous policy remains unverified because the available installer predates this source. No evidence supported changing Qt close or Sidecar cleanup code.

**Disposition:** `IMPLEMENTATION_DEFECT` in the old launcher test fixture caused a persistent offscreen product instance; the currently running instance is a real environment condition. Source recovery behavior is improved, but user-profile recovery remains pending safe closure of PID 55272 by the user after checking unsaved work.
