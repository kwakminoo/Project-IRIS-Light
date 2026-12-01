# Stage 03 — product and environment certification handoff

Date: 2026-12-01 KST. **HOTFIX PARTIAL; Wave 2 entry NO-GO.** Stage 04 was **not** started. Read this with the eight topic reports in this directory and the inherited Common Contract. Source HEAD remained `ef303f97553b8c45991a14cf8add35d4cf7d8706` on `main`; pre-existing Stage 01/02 dirty files were preserved. No product code, test criterion, dependency, installed IRIS, user data, credential, VM setting, commit, push, or release was changed. Stage 03 added reports and isolated temporary build/evidence only.

## Evidence and results

| Stage check | Current-source result | Evidence / decision boundary |
| --- | --- | --- |
| Source/environment | 1,031 source/test/script/packaging inputs hashed; Windows 11 Home, Python 3.13.7, Owned runtime PIN `a382af23f4c067d23463b5781958684c2cda82bc` | `.tmp/wave18-hotfix2/stage-03/source-fingerprint.json` |
| FPR-13 complete original matrix | **24 PASS / 1 UNVERIFIED / 0 FAIL**, exit 0 | `fpr13-full/results.json`; IDE product row still UNVERIFIED |
| Supplemental IDE Product Control | IRIS IDE Control API **9/9 functional steps** in synthetic workspace; original harness **2/2 post-close `0xC0000409`**, five diagnostic variants also abort (including real Qt event loop) | `ide-gui*.log`, `ide-*-probe.log`; lifecycle FAIL, cause UNRESOLVED, human IDE approval/denial unverified |
| Gateway/MCP | Focused **41 passed / 1 skipped**; local Gateway MCP, Gateway restart and MCP timeout probes each exit 0 | `gateway-mcp-pytest.log` and three result JSONs; human MCP decision pair unverified |
| PDF/attachment/vision/voice | Focused **137 passed**, exit 0 | `media-pytest.log`; live Vision/STT/TTS/playback with real Profile/device unverified |
| Current-source Setup | Isolated Inno compile PASS; **4,770** payload files; artifact SHA-256 `105F3FF3EF23C099400360F9AF1B75DE4E36BDB7647F52425FA280B64DC397AF` | `installer-payload-manifest.json`, `installer-artifact-hash.json`, `installer-compile.log`; packaged install not run |
| Clean Windows | **ENVIRONMENT_BLOCKED** | No isolated VM/approved test PC; all fresh install through reinstall/cleanup scenarios remain unverified |
| Full core pytest, first run | Printed **1459 passed / 3 skipped**, then Windows access violation (`0xC0000005`), process exit `-1073741819` | `full-pytest.log`; **not a PASS** despite summary. The faulting native module was not captured for this invocation. |
| Full core pytest, isolated repeat | **1459 passed / 3 skipped / exit 0** in 249.55 s | `full-pytest-repeat.log`; intermittent first-run abort remains UNRESOLVED |
| Focused Stage 01/02 startup and lifecycle regressions | **72 passed / exit 0** | `startup-lifecycle-focused.log` (`test_gui_singleton_recovery`, launcher, product lifecycle, Delegate, Routine) |

Commands and detailed scope are recorded in each report. Full pytest command was `.venv\Scripts\python.exe -m pytest -q tests --tb=line` with `PYTHONFAULTHANDLER=1`; the first and repeat logs are separate. `git diff --check` found no whitespace error (only existing LF/CRLF warnings). FPR actual local hello and Shell turns satisfy the stage's local-model-turn requirement; fixture and live evidence were not merged.

## Open defects and blockers

1. **P1 candidate, UNRESOLVED:** isolated actual IRIS IDE open/write/edit/read/run succeeds, then product GUI check exits `0xC0000409` on close. Same result in original, real Qt event-loop, and other diagnostic-only variants. No Python traceback or proven source-level cause; the exact native teardown defect remains unresolved. Do not certify IDE lifecycle, reconnect, or packaged IDE Product Control. Preserve the failing logs and reproduce under an installed current-source build in a disposable VM.
2. **P1 candidate, UNRESOLVED:** first full core run aborted with a native access violation after a green pytest summary; sequential repeat exited 0. This matches the class of Stage 02 intermittent post-summary/native teardown risk, but the exact faulting module and trigger were not isolated. A green repeat does not erase it. Preserve `full-pytest.log` and `full-pytest-repeat.log`.
3. **BLOCKED, inherited mandatory gate:** clean Windows Setup lifecycle. New package exists, but no authorized isolated Windows environment. Fresh install, first launch, duplicate protection, unexpected exit, upgrade, rollback, data preservation, uninstall/reinstall and owned-process cleanup cannot be PASS. Version remains `0.1.18`, so a higher-version upgrade also needs a versioned candidate.
4. **UNVERIFIED:** human IDE and MCP approve/deny pairs, actual external Cursor/VS Code Product Control, live equipment/Profile media, and seven W18 Hermes investigation rows. Stage 02's other context, Todo, Routine exact-result, and non-cancellation relaunch gaps remain as inherited; this stage did not silently close them.
5. The real user-profile IRIS PID **55272** was still observed read-only. It was not terminated. The owner should inspect unsaved work before a fresh launch on that same profile.

The eight topic documents specify evidence layers, implementation versus environment classification, and minimum user actions. Stage 04 may independently recertify only after explicit user initiation; current Stage 03 evidence does not establish Wave 2 GO.
