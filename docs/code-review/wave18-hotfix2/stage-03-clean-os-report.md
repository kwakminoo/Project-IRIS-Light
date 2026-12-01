# Stage 03 — Clean Windows certification

Date: 2026-12-01 KST. **ENVIRONMENT_BLOCKED; NO-GO for Wave 2 entry.** No isolated Windows VM or explicitly approved disposable Windows test PC was provided. This host is Windows 11 Home with a live user IRIS session; `Get-VM`, VirtualBox and VMware CLI were unavailable. `vmcompute` running is not evidence of a clean Windows VM. No virtualization feature, host settings, installed IRIS, or user profile was changed. The new current-source installer is available at `.tmp/wave18-hotfix2/stage-03/installer-build/dist/IRIS-Setup.exe` with SHA-256 `105F3FF3EF23C099400360F9AF1B75DE4E36BDB7647F52425FA280B64DC397AF`.

| Clean OS scenario | Status |
| --- | --- |
| Fresh install; first launch; normal exit; re-launch; duplicate launch protection | BLOCKED |
| Unexpected exit recovery; update; rollback; user data preservation | BLOCKED |
| Uninstall; reinstall; owned process cleanup | BLOCKED |

Required environment: a disposable Windows 10/11 x64 VM or approved test PC, snapshot/restore capability, internet access for Setup dependency resolution, enough free disk for installed Python/dependencies/model, and permission to install/uninstall IRIS there. Keep it separate from the current host and use synthetic user data. A second snapshot after initial install is needed for update and rollback. Do not promote this gate to release-only or PASS without an explicit change to the inherited Common Contract.

Minimal user action: provide access to that clean Windows environment (or identify an approved disposable test PC) and make the current-source artifact available inside it. No host virtualization configuration change is requested.

Once ready, in the **test VM only**:

1. Verify `Get-FileHash .\IRIS-Setup.exe -Algorithm SHA256` equals the hash above; snapshot the clean OS.
2. Run `Start-Process -Wait -PassThru .\IRIS-Setup.exe -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/LOG=install.log'`. Check exit status, setup logs, installed `REVISION`, PIN and source-file hashes against the payload manifest.
3. Start the installed `dist\IRIS.exe` with the VM's test profile. Capture visible responsive window, first-run state, one model/tool turn if a local model is available, normal exit, immediate relaunch and duplicate-launch denial without a second DB writer.
4. Test an unexpected exit using only the VM's verified IRIS PID; relaunch and inspect DB integrity and owned child processes. Record IDs before any process cleanup.
5. Seed synthetic user data, snapshot it, install the previous and current package in controlled order, test same-version replacement/update and rollback, compare data hashes and settings, then uninstall/reinstall. Verify only IRIS-owned processes and install-local files are removed. This package still reports `0.1.18`, so a true higher-version upgrade requires a separately versioned candidate.
6. Restore the clean snapshot after evidence collection. Keep install/uninstall logs, crash reports, process tree, data hash manifest and pass/fail per scenario.

The FPR `installer_lifecycle` PASS covers isolated Owned engine install/update/recovery, not this Setup.exe or clean OS behavior.
