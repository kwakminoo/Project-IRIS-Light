# Independent final verdict — Wave 1.8 Hotfix 2

Date: 2026-12-01 KST. Certification target is the uncommitted current source in [the final fingerprint](final-source-fingerprint.json); its 1,031 inputs match Stage 03 exactly. This decision does not authorize Wave 2 implementation, commit, push, release or migration.

| Decision | Verdict | Binding reason |
| --- | --- | --- |
| **WAVE 2 DEVELOPMENT ENTRY** | **NO-GO** | The unchanged Common Contract requires clean Windows installation lifecycle for development entry; no isolated VM/approved PC exists. The independent IDE GUI close also reproduces a native abort, and Track A/full lifecycle gaps remain. |
| **PRODUCTION RELEASE** | **NO-GO** | IDE exit failure, FPR IDE UNVERIFIED, installed-product lifecycle and human permission pairs unverified; a clean pytest exit cannot certify a release package. |
| **MIGRATION** | **NO-GO** | No installed upgrade/rollback/data-preservation evidence. `legacy_migration_approved` remains false; no user data or installation was changed. |

The source-path startup fix is supported by ten clean independent relaunches, five abnormal-recovery relaunches, healthy synthetic DB and focused tests. It does not remove the real user-profile hidden instance or certify installed first launch. Full pytest is 1459 passed/3 skipped/exit 0; original FPR-13 is 24 PASS/1 UNVERIFIED/0 FAIL; the IDE supplemental product process independently exits `0xC0000409` after functional actions. Gate 11, 12, 14 and 15 are not PASS. F MCP exact-output failure and other model deviations are kept separate from system correctness and remain `UNRESOLVED` for attribution under the inherited six conditions.

## Bounded repair and verification queue

1. **Return to Stage 03 IDE/GUI lifecycle (P1 candidate).** Reproduce the `0xC0000409` with the current isolated IDE profile under a native dump/debugger, identify the faulting module and ownership path, add a failing close/exit regression, make only the proven source fix, then rerun IDE functional, approve/deny, disconnect/reconnect and installed-profile close. Preserve Stage 03's seven and Stage 04's one failing logs. Do not classify the root from the exit code alone.
2. **Return to Stage 02/03 native teardown regression (P1 candidate).** Obtain a dump on any repeated post-summary `0xC0000005` full-pytest exit; identify the faulting module, process tree and concurrency conditions. Require exit-0 full-suite reruns and focused Routine/Memory/IDE close evidence after a demonstrated fix. The Stage 04 green run is evidence of non-reproduction, not closure of the historical abort.
3. **Return to Stage 01/02 product correctness.** Extend the Provider-boundary harness through actual `MainWindow` approval dispatch and persisted model-turn DB effects. Replay exact historical Todo/Delegate and F MCP calls, plus malformed/timeout/cancel/duplicate-side-effect/context cases. Keep old tests and criteria; capture sanitized raw Provider calls for six-condition failure attribution.
4. **Return to Stage 03 environment certification.** On a disposable Windows 10/11 x64 VM or approved test PC, hash the current-source Setup artifact, install, launch, exit/relaunch, duplicate/abnormal recovery, update/rollback, user-data preservation, uninstall/reinstall and owned-process cleanup. A versioned upgrade candidate is needed to certify higher-version upgrade; current Setup remains `0.1.18`.
5. **Close mandatory feature evidence.** Complete human IDE/MCP approval and denial, real Profile/device media, seven Hermes W18 investigation rows, effective context and remaining live Memory/Routine/Skill/Delegate interruption/cross-process cases. Re-evaluate every Gate A/B/C after fixes; do not relabel W18 essentials as optional.

No repair was made inside this independent Stage 04 session. The queue is bounded to demonstrated failures and contract gaps; each return needs a fresh fingerprint and raw pass/fail evidence before another GO decision.
