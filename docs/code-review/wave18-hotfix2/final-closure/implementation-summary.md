# Implementation summary

Current source fingerprint: `final-source-fingerprint.json`; historical reports remain unchanged.

1. **Approval:** all confirmed ActionRegistry paths go through a fail-closed Shell Box. Persisted Always is narrowed to action/workspace/exact arguments; approval arguments are snapshotted; one-use request IDs travel with results. Process cards use a finalized plan fingerprint. Actual Process GUI Skip/Run/pending-close proof passed.
2. **Native close:** `HistoryEmbedWorker` was missing from the deferred close list, causing the original Qt fatal abort. A later independent `0xC0000005` was traced to model-cleanup HTTP probe threads outliving their Qt owner. Both lifetimes were repaired with cancellation and joining. Functional IDE close cohorts and other affected paths are in `lifecycle-verification.md`.
3. **Execution History:** an opt-in local SQLite event store and Wiki reading copy were added. Defaults are OFF/30 days/500 runs, training eligible false. Settings and Wiki deletion controls were added; default Wiki context excludes execution notes. Current source captures chat, Gateway and Routine request/model/tool/approval/terminal events where those boundaries exist. Several requested metadata/privacy proof paths remain incomplete.
4. **Verification:** regression-first focused checks, all eight local and five free-endpoint diagnostic slots, actual GUI Control Process clicks and IDE functional repeats were run. The first full pytest exposed six integration failures, fixed before the final first-party run (1479 passed, 3 skipped, exit 0). The near-limit local slot safely failed with a typed context overflow; F MCP was 2/3 exact and F Todo 1/2 complete. C exact ID was unavailable. Historical cohorts were not combined with current denominators.

No commit, push, release, migration, model download or Wave 2 code was performed. Final assessment remains `PARTIAL` until all mandatory implementation and independent review conditions are met.
