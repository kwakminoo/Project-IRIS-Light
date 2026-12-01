# Post-certification startup recovery and chat top-effect removal

Date: 2026-12-01 KST. This work follows Stage 04. Its `final-source-fingerprint.json` describes the earlier source and **does not certify these new UI edits**. No commit, push, installer overwrite, release, migration or Wave 2 development was performed.

The new 1,031-input aggregate source SHA-256 is `dcabad24b34f10224384086befe79f7a4bb9fe650a7986712dce4c6bc937e4e1`. `.tmp/startup-shadow-fix/source-fingerprint.json` records per-file old/new hashes for the four changed UI/check files; no other source input differs from the Stage 04 fingerprint. The previously built installer was not rebuilt, so it does not contain this UI change.

## Startup finding and recovery

The “already running” dialog was caused by a real, hidden singleton holder, not a stale lock file. PID 55272 was `python.exe -m iris -q tests -o addopts=`, with `QT_QPA_PLATFORM=offscreen` and `PYTEST_CURRENT_TEST=tests/test_launcher_failure_report.py::RunAndWatchTests::test_silent_death_is_surfaced_with_reason (call)`. Its parent PID 44172 had the same test environment. Neither had a visible IRIS window; the lock record named 55272, and authenticated `window.show` did not produce a native visible window. Task Manager would list the process as Python, which explains the user's observation.

The earlier Stage 01 launcher-fixture source fix already prevents that test from importing the editable IRIS package again. Before cleanup, a new user-profile singleton probe failed (`startup-red.log`, exit 1). The exact test process lineage, environment, parent relationship, lock owner and absence of a visible window were checked immediately before terminating **only** PIDs 44172 and its descendants 55272, 48168, 34600, 48876 and 18328. No unrelated process or user file was removed. Afterward singleton acquisition succeeded (`startup-green.log`, exit 0) and the user-profile SQLite `quick_check` returned `ok`.

The desktop `IRIS.lnk` targets this repository's `dist/IRIS.exe`. It was launched normally. New lock owner PID 45608 is `pythonw.exe -m iris` with a visible native IRIS window; the previous test PIDs are absent. A duplicate-launch probe observed `second_owner=false` and `existing_window_visible=true`, proving it restores the current window without weakening the singleton. A separate test-profile `MainWindow` launch and normal close exited 0 (`isolated-product-close.log`); this was one process after the UI edit, not a new ten-run cohort. The user application remains open. A separate nested Start Menu shortcut still targets `C:\t\iris-setup-test`; it was not changed because it belongs to a prior isolated Setup test, and its installed source was not certified here.

## Chat top effect

The primary H1 transcript injected a 24-pixel dark `body::before` gradient whenever scrolled. The legacy chat log applied a `_ChatTopFade` graphics effect. Both were removed. The H1 `is-scrolled` class toggles, which served only that gradient, were deleted; scroll notification and hold/follow logic remain.

The new `test_chat_has_no_top_shadow_or_fade` failed first on the old CSS (`shadow-red.log`), then passed after the change (`shadow-green.log`). The existing real H1 scroll check initially failed because it still required the removed gradient; it now asserts that the pseudo-element has no content at top and after scrolling. It retains all scroll position and hold/follow assertions. Focused chat, singleton and launcher tests: **24 passed, exit 0**. Broader relevant chat/rendering/message/lifecycle/startup tests: **56 passed, exit 0**. Actual desktop IRIS showed a visible responsive window, and the duplicate restore probe passed. Raw logs are in `.tmp/startup-shadow-fix/`.

Remaining risk: the old Stage 03 IDE GUI close `0xC0000409` and Clean Windows installation gate were outside this fix and are still unresolved. This change does not promote the previous Stage 04 NO-GO verdict. The separately installed/test shortcut has not been replaced.
