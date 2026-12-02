# Wave 1.9 Hotfix Phase 02 — final handoff

2026-12-02 KST. **CONDITIONAL_READY**: implementation/CPU validation complete, actual GPU ordinary chat and scoped Artifact retrieval pass; the combined multi-step GPU task did not complete. This is not an unconditional integration PASS.

| Completion question | Evidence-based answer |
|---|---|
| 1. Is CPU offload acceptable? | For the bounded verified workload, yes. Partial MoE CPU allocation is about 1.60 GB / 11.1% of reported model memory, not compute share. Concurrent Commit stability is not established. |
| 2. What caused the Q8 format error? | Observable instruction-format miss: correct receipt wrapped in valid JSON. No evidence of Q8 precision, parser, schema or context overflow as causal defect. |
| 3. Selected context/cache? | GPT-OSS 20B original MXFP4, 131,072 actual allocation/effective Core, q8_0 K/V, Flash Attention, EAGER, parallel 1, max-loaded 1, High, no cloud. Dedicated 11437 only. |
| 4. Shared runtime defects fixed? | Task-irrelevant tool expansion, destructive history pruning and unrecoverable old-result replacement are addressed. Existing CUDA/parser recovery preserved. Universal task completion is not claimed. |
| 5. Always sent to model? | Identity/essential behavior, active user/history, current relevant schemas, state and discovery bridges, scoped necessary results. No full Setup Protocol, registry catalog, Wiki or task archive. |
| 6. Largest prior cost? | Schemas in the ordinary captured fixture; synthetic user input in Phase 01 long-context tests. Later failed Phase 02 work accumulated assistant history/generation. |
| 7. What moved outside context? | Long safe native results stored in existing SQLite/GZIP with scoped IDs; discoverable tool schemas remain in the host registry. |
| 8. Less ambient tool loading? | General-question serialized schemas 1,174→372 tokens at the compact selector; 3,308→372 for the large selector. |
| 9. Is the 2,000-character loss fixed? | V2 history had already preserved larger results. This phase adds model re-query beyond previews. Privacy/upstream truncation limits remain explicit. |
| 10. Can omitted results be retrieved? | Yes: authorized, intact, unexpired saved projection supports metadata/range/literal search. Expired/redacted bytes cannot be reconstructed. |
| 11. Prevent unnecessary rerun? | Retrieval never invokes the source; actual GPU search/read passed with zero source calls. No universal semantic command deduplication was added. |
| 12. Important task/history kept? | Original history is no longer blindly pruned. Existing Todo dependencies/evidence and scoped result references persist; CPU reload checks pass. Long-run reasoning retention is a separate gate. |
| 13. Token/work efficiency? | Actual ordinary input 1,075→668, both correct. Focused query: 3 model calls, 2 tools, 16.82 s. Combined task failed, so no broad success-rate/performance improvement claim. |
| 14. Existing IRIS-Model compatibility? | 132 existing names/parameter schemas retained, one description clarified, new artifact_read. No dataset/weight changes; no automatic retraining requirement for unchanged calls. |
| 15. Enter Phase 03? | Conditional entry for remaining focused validation; not unconditional runtime acceptance. See phase03-entry-gate.md. |

## Changed implementation and checks

Shared selector, Sidecar context/history/result handling and cache telemetry, trusted Engine Artifact routing, Speak query grant, new small result-store adapter, privacy token-count whitelist and selector self-check. Three regression test files cover the changes. No installed Core/vendor rewrite or new dependency. Exact source hashes and baseline dirty HEAD are in tool-contract-manifest.json. Other pre-existing/concurrent workspace changes were preserved and are not attributed to Phase 02.

Related regressions: **220 passed, 1 skipped**. Final focused check: **55 passed**; fast Core: **78 passed**; final selector/Artifact check after cleanup: **30 passed**. These overlap. Actual final Core ordinary chat and real native saved-result search/range both succeeded. See [validation-results.md](validation-results.md) and [gpu-validation-status.json](gpu-validation-status.json).

The corrected combined GPU attempt hit ordinary 8,192 output tokens, then the live Commit guard cancelled the next call below 8 GiB. It produced no verified file fix. The earlier fixture bug and failed attempts are retained, not discarded or reclassified as success. No OOM loop, model weight/digest change, system-memory setting change, training interruption, global user-model replacement, remote deployment or official benchmark rerun.

## Handoff links

- [Supplemental runtime gate](phase01-supplemental-gate.md), [runtime readiness](runtime-readiness.json), [Q8 format analysis](q8-format-error-analysis.md)
- [Architecture before](context-architecture-before.md), [component audit](context-component-audit.md), [root causes](root-cause.md), [architecture after](context-architecture-after.md)
- [Implementation](implementation.md), [context contract](context-manager-contract.md), [tool loading](tool-loading-contract.md), [Artifact contract](artifact-store-contract.md), [task state](task-state-contract.md)
- [Numeric comparison](context-cost-before-after.json), [CSV](context-cost-before-after.csv), [training contract delta](training-contract-delta.md), [manifest](tool-contract-manifest.json)
- [Remaining work / Phase 03 gate](phase03-entry-gate.md)

The verified dedicated server was left with GPT-OSS loaded at the final observation. Loading expiry and user activity can change it afterward; use fresh `/api/ps` and the guarded launcher. Historical benchmark results were preserved; only ongoing recovery-server stdout/stderr hashes differ from their earlier snapshot.
