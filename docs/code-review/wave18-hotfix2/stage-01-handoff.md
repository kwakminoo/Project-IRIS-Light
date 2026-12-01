# Stage 01 handoff — 2026-11-30 KST

## Decision

**PARTIAL; Wave 2 entry remains NO-GO.** The user-reported startup symptom has a concrete cause, the test fixture leak is fixed, duplicate-launch restoration now checks a native visible window, and 16 Provider-boundary E2E scenarios pass. Complete Startup acceptance and the full requested deterministic E2E matrix remain unverified. This stage's PASS rows cannot certify those gaps.

## Source and tests

- Baseline HEAD `ef303f97553b8c45991a14cf8add35d4cf7d8706`, initially only the untracked Hotfix 2 Common Contract. No commit, push, installer, migration, user data reset or unrelated process termination.
- Changed source: `iris/__main__.py`, `iris/system/gui_singleton.py`, `iris/engine/runtime.py`, `tests/test_launcher_failure_report.py`. Added `tests/test_gui_singleton_recovery.py`, `tests/test_wave18_hotfix2_provider_e2e.py`, five reports in this directory, and the Master Contract at `docs/prompts/wave18-hotfix2/00_MASTER_Common_Contract.md`.
- First failing records: `.tmp/wave18-hotfix2/stage-01/{startup-red,startup-native-red,launcher-fixture-red,provider-negative-red}.log`. Baseline/final source hashes in the same directory. Focused startup/launcher **9 PASS**; real isolated `MainWindow` normal relaunch **10/10** and abnormal recovery **5/5** in the same profile; Provider-boundary **16 PASS**; focused Provider+Host Evidence at an earlier point **21 PASS**; final complete pytest **1453 passed / 3 skipped / exit 0** in 240.61 s. One actual local `gpt-oss:20b` hello turn PASS, 54.377 s, selection unchanged. `git diff --check` no whitespace errors; only a line-ending warning.

## Current launch instruction

The user's original profile still had **PID 55272** (`.venv\Scripts\python.exe -m iris -q tests -o addopts=`, offscreen Qt) at the final observation. It is a real owner, so another launch on that profile is **not yet a normal fresh start**. The user must inspect that exact process and any unsaved work, then close it safely or restart Windows. After it is gone, launch the current **source** and check that a visible, responsive window opens; the old installer does not contain this fix. We did not terminate PID 55272, its parent, or sidecars. No lock/token deletion is required or recommended.

## Work needed before Stage 02 results can support recertification

1. The isolated `MainWindow` 10/10 and 5/5 loops passed with first-install warmup/update/toast startup tasks disabled. Still verify the exact entry-point/launcher, tray restore, native HWND foreground/interactivity, Sidecar/Worker cleanup, and no duplicate DB writer. Test a deliberately orphaned Sidecar and current-source installed/development identity when a current installer and clean Windows environment exist.
2. Extend the Provider-only response fixture through the actual GUI/DB path and the remaining full Todo, Clarify, Delegate, Memory, Skill and context scenarios. Add malformed responses, timeout, in-flight cancellation, missing evidence, fabricated completion, tool failure/recovery, DB side-effect deduplication and context overflow. Keep real policy, approval, dispatcher and tools; only script the Provider boundary.
3. Replay the historical Todo and Delegate prompts exactly with captured model tool schemas/raw calls and persisted host state. Todo's exact-one-token gate is a harness defect, but the extra call's cause is unresolved. Delegate aggregate's optional-field `invalid_arguments` remains unresolved. Do not label either `MODEL_LIMITATION` without all six inherited conditions.
4. Stage 02 may then run live-model/lifecycle work only under its own prompt and independent fingerprint. Use only `gpt-oss:20b`, `openai/gpt-oss-20b`, and `nvidia/nemotron-3-ultra-550b-a55b`; NVIDIA only at the approved free endpoint. Record unavailable providers as `ENVIRONMENT_BLOCKED`. Keep Track A/B/C denominators separate.

Stage 02 was **not started**. These are handoff items, not a claim that missing Stage 01 acceptance is complete.
