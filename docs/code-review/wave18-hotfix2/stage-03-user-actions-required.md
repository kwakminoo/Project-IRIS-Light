# Stage 03 — user actions required

Date: 2026-12-01 KST. The following are the **minimum actions needed to close blocked acceptance**, not requests to relax the contract.

1. Provide a disposable Windows 10/11 x64 VM with snapshot/restore or name an approved test PC. The new installer is `.tmp/wave18-hotfix2/stage-03/installer-build/dist/IRIS-Setup.exe` (SHA-256 `105F3FF3EF23C099400360F9AF1B75DE4E36BDB7647F52425FA280B64DC397AF`). Run the procedure in `stage-03-clean-os-report.md` there. No clean-OS row is currently PASS.
2. For IDE human approval acceptance, use only a disposable IRIS profile and temporary workspace: approve one write/run, deny another, check denied side effects are absent, disconnect/reconnect, then close and relaunch. Capture whether the `0xC0000409` IRIS IDE close abort repeats. Separate VS Code installation is needed only if VS Code itself must be certified; Cursor is installed but was not exercised as the Product Control target in this stage.
3. If live Voice/STT/TTS/Vision acceptance is required now, select a disposable Voice/Profile/model and approved audio devices, then authorize a short synthetic capture/playback test. Current component tests passed; live equipment/profile results remain unverified.
4. The existing user-profile IRIS process **PID 55272 was still present at the final read-only observation**. Inspect it for unsaved work and close it through its normal owner/UI path or restart Windows before attempting a fresh launch on that same real profile. This stage did not terminate it or delete any lock/token file.

No approval is needed for the completed read-only checks, isolated source build, or test Workspace actions already reported. Stage 04 was not started.
