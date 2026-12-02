# Implementation and validation stages

| Stage | Initial failure | Minimal change | Evidence |
|---|---|---|---|
| Runtime baseline | Phase 01 documented format limitation | Inspect original responses, current processes, allocation/logs; keep Q8 | Supplemental gate, baseline JSON |
| Tool selection | 3 failing selector contracts | Remove context-size ambient/catalog expansion; accumulate task domains; PDF search description | stage2-red/green, 24 passed, fast Core 75 passed; real local input 1075→668 |
| Artifacts | 7 failing preservation/access/compaction contracts | Reuse ExecutionStore; host-scoped native query; bounded previews and safe stubs | stage3-red, CPU host/provider tests; fast Core 78 passed |
| Context/task | Prior constraint dropped; continuation selector absent | Preserve history, disable opaque GPT-OSS auxiliary summarizer, recoverable compaction, recent user intent | stage4-red/check; focused group 64 passed |
| Regression | Stale test assumptions and fixture error | Update tests for recoverable pruning/observed allocation; honor existing rel_path fixture argument | regression-tests.txt: 220 passed, 1 skipped |

Production changes are in `engine/tool_surface.py`, `engine/_sidecar_main.py`, `engine/runtime.py`, `infrastructure/speak_capability.py`, `storage/result_artifacts.py`, `storage/execution_privacy.py`. The tool-surface self-check now checks task-selected tools instead of the deleted ambient constant. Tests and reproducible synthetic scripts accompany them. Full SHA256s and the dirty base revision are in the contract manifest.

The new Artifact tool is handled in the trusted Engine after immutable binding checks, with explicit argument validation and source-action grant checks. It is intentionally unavailable through an unscoped direct Speak invocation. Benchmarks and user result stores have separate roots; neither is automatically training-eligible. Database/IO failure leaves original output intact and may cause a subsequent honest context block.

No installed Core/vendor rewrite, setup-protocol change, weight quantization, new dependency, global model selection, remote write or user-process termination. The initial failed real artifact attempt is retained. A corrected replay was first deferred by memory/server-conflict gates, then ran after the other model naturally expired. It failed to finish: first response hit the ordinary 8,192-token generation cap and the next call was cancelled below 8 GiB Commit headroom. A focused actual-Core Artifact search/read passed in 16.82 seconds with no source re-execution; final ordinary conversation also passed. See validation-results.md for the distinct scopes.

A concurrent document test initially expected the wrong `engine_tool_schemas` envelope. Its separate workspace edit corrected that during this task; it passed on the subsequent fast run. That change is not attributed to this phase. Existing dirty edits are preserved.
