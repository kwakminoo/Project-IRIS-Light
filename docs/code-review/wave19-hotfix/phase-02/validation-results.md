# Phase 02 validation results — 2026-12-02 KST

Overall **CONDITIONAL_READY**. Implementation and CPU contracts pass. Actual GPT-OSS ordinary chat and scoped saved-result retrieval pass. The combined multi-step workflow did not finish; its failures remain in the evidence and prevent unconditional integration acceptance.

## Runtime and resource evidence

Dedicated endpoint `http://127.0.0.1:11437`, original GPT-OSS 20B MXFP4 digest, context 131,072, actual Q8 K/V, Flash Attention, EAGER, parallel 1, max-loaded 1, High reasoning, no cloud. `final-model-show.json`, `final-allocation.json` and `runtime-log-extract.txt` independently distinguish model maximum, allocation and runner implementation. Installed Core and vendor fingerprints match for the four inspected files (`core-source-fingerprints.json`). They were not modified.

Latest runner: n_ctx=131072, n_seq_max=1, 25/25 GPU layers with two overflowing MoE portions; CUDA model buffer 11,766.68 MiB and CUDA_Host 1,374.61 MiB. Main Q8 K/V 1,632 MiB, sliding-window 9.56 MiB. `/api/ps` total 14,393,330,889 bytes vs VRAM 12,792,511,854. Layer count does not mean zero CPU offload.

Windows/WSL process checks found no IRIS-Model training. Existing Docker services and other Ollama servers were preserved. A temporary nomic-embed-text allocation on 11434 caused a guard refusal; validation resumed only after its natural expiry. Only the selected owned idle runner was unloaded/reloaded. No page-file or system-memory settings changed.

Resource samples are machine-wide, approximately once per second. `memory-before.json`, `memory-final.json`, `gpu-final.txt` are snapshots, not peaks. `cpu-during-validation.json` is one CPU sample (72.2%), not per-process or peak utilization. Missing CPU peak/per-component memory metrics are null, not inferred.

## CPU and regression checks

| Check | Result | Evidence |
|---|---|---|
| Related regression suite (19 files) | 220 passed, 1 skipped | regression-tests.txt |
| Final focused context/history/Artifact group | 55 passed | final-focused.txt |
| Fast Core checks | 78 passed, 1,633 deselected, 2 existing warnings | final-core-smoke.txt |
| Final selector/Artifact tests after dead-code cleanup | 30 passed | final-tool-check.txt |
| Tool-surface runnable self-check | PASS, visible 5 / deferred 3 | `python -m iris.engine._check_tool_surface` |

The counts overlap; they are not a sum of distinct tests. The skipped test is the platform-dependent symlink capability check. Initial failing regression outputs and stage-specific green checks remain alongside final results. Regression tests cover authorization, field bounds, integrity, quota, expiry, privacy, SQLite failure fallback, call IDs, benchmark isolation, original constraints and Todo evidence persistence. Actual installed Core against a scripted provider completes an error/retrieval loop with the source executed once; that CPU test is not a real-model reasoning score.

## Actual local-model results

| Scenario | Prompt tokens | Generated tokens | Finish | Time | Result |
|---|---:|---:|---|---:|---|
| Ordinary before | 1,075 | 58 | stop | 7.76 s total / 2.303 s provider | PASS, answer 62 |
| Ordinary final | 668 | 70 | stop | 6.85 s total / 1.556 s provider | PASS, answer 62 |
| Saved-log search | 850 | 718 | tool_calls | 7.574 s provider | PASS |
| Saved-log range read | 1,869 | 268 | tool_calls | 2.296 s provider | PASS |
| Saved-log final answer | 2,446 | 172 | stop | 1.520 s provider | PASS, AX7391 |
| Corrected combined workflow, first call | 1,038 | 8,192 | length | 68.272 s provider | FAIL, no tool call |

`live-artifact-read.json`: the independent 3,000-line synthetic log was pre-saved through the real store. The actual installed Core/model searched and read it through the native host boundary, three model calls/two Artifact calls, 16.824 s total, zero original-source calls. Peak VRAM 15,470 MiB, minimum Commit free 8.363 GiB and RAM free 16.733 GiB. Cached tokens were 0 / 1,552 / 2,121. This proves saved-result retrieval, not the whole automatic-source/archive/edit workflow.

`live-artifacts-after.json`: original combined attempt failed (fixture mishandled valid rel_path; model also issued invalid query bounds). Retained 17 model calls, source-call attempts, tokens and resource samples. Minimum Commit free reached 5.39 GiB. The adapter and bounds descriptions were corrected, and subsequent harness runs gained a continuous 8 GiB guard.

`live-artifacts-verified.json`: corrected combined run lasted 98.598 s, completed one model response and no source tool calls; the next in-flight call was cancelled by the Commit guard. Peak VRAM 15,483 MiB, minimum sampled Commit free 7.282 GiB. The cancelled call has no completed usage record. File verification failed. No observed CONTEXT overflow; the first response exhausted the ordinary generation ceiling. This does not establish a common parser failure or an Artifact-store failure, but it remains a real task-quality/resource failure.

Ordinary runtime uses 8,192 output + 4,096 safety reserve (118,784 input budget). The separate Phase 01 experiment reserves 16,384 + 4,096 (110,592 input). These Phase 02 ordinary Core tests did not silently alter that production generation setting or claim a fresh 16,384-generation comparison.

## Required scenario coverage

| Scenario | CPU / persisted contract | Real-model scope |
|---|---|---|
| Ordinary chat | PASS | PASS current |
| Multiple tool calls | PASS | PASS search + range; combined workflow incomplete |
| Long terminal log/error search | PASS automatic archival | PASS pre-saved synthetic log search; combined source workflow incomplete |
| Long document relevant-part read | PASS range/JSON/long-line | NOT_COMPLETED in current combined GPU attempt |
| File edits and tests | PASS scripted source/evidence | Historical Phase 01 PASS; current Phase 02 combined FAIL |
| Query previous result without rerun | PASS, source once | PASS, no original-source execution |
| Long-task constraints/state | PASS history/Todo reload | Phase 01 long-context evidence only; no fresh long GPU stress claim |
| Tool error recovery | PASS installed Core + scripted provider | Invalid bounds rejected in failed attempt; no completed combined recovery score |

## Context cost and cache

Exact runner tokenization of serialized tool JSON: general-question schemas 1,174→372 at the compact selector and 3,308→372 at the 128K selector. The ordinary Sidecar already capped the tool-selection window at 8K, so the 3,308 figure is not its old ordinary request cost. Visible general-question tools are state plus search/describe/call; the rest remain discoverable. Actual ordinary input fell 37.9% (1,075→668) with both answers correct. This is one paired sample, not a statistical throughput/success-rate claim.

Component rough estimates, exact serialized-schema counts and actual provider totals are labeled separately in `context-cost-before-after.json/csv`. Memory/Wiki/tool-result components are zero in the ordinary synthetic fixture; their costs in arbitrary real tasks are not zero. Measured prefix reuse in the three-call query is evidence of cache operation. There is no controlled before/after cache-speed experiment or universal hit-rate claim.

`provider-component-tokens.json` additionally tokenizes saved payload groups with the actual runner: ordinary system 399, user 29, tools 1,174→372. These serialized groups cannot be summed as Harmony usage. Later loop captures intentionally omit private reasoning; the component record labels those projections rather than claiming complete-payload measurements.

No F16/full benchmark/long stress/training run. Benchmark files were not edited: the historical hash comparison reports 233 unchanged and two changed live recovery-server logs. Their ongoing process output is distinguished from stored benchmark results; log prefix preservation is not claimed by a whole-file hash comparison.
