# Stage 02 — matched live model comparison

Date: 2026-12-01 KST. **PARTIAL**, Wave 2 entry remains **NO-GO**. This is Track B live-model evidence; Stage 01 deterministic evidence and Track C provider availability are not interchangeable. Source baseline: `.tmp/wave18-hotfix2/stage-02/baseline.json`, HEAD `ef303f97553b8c45991a14cf8add35d4cf7d8706`; all seven Stage 01 source/contract hashes matched before testing. Stage 02 later made failing-test-backed Skill Host Evidence, GUI Routine model-route, Delegate Child cleanup and Routine Worker close fixes. The matched comparison tasks predate these edits; their attempt results are retained as observed and are not a post-fix regression claim. See `stage-02-model-results.csv` for each actual attempt, host evidence, token/context counts and latency. Synthetic fixtures and isolated homes only.

## Preflight

| Code | Actual model / provider | Parameters (total / active) | Availability, tools, streaming | Context: advertised / requested / loaded / safe usable |
| --- | --- | --- | --- | --- |
| L | `gpt-oss:20b` / Ollama 0.40.15 | local metadata 20,914,757,184 / published 3.6B | API 200, autonomous tool call 1/1, stream 50 chunks; preflight tool 11.281 s, stream 0.411 s | 131,072 / preflight none; run config 64,000 / observed 4,096 / product estimate 4,096 |
| C | `openai/gpt-oss-20b` / approved NVIDIA free catalog | published 21B / 3.6B | **ENVIRONMENT_BLOCKED**: ID absent from authenticated 30-model free catalog; no model request or substitution | family 128k / none / unknown / unknown |
| F | `nvidia/nemotron-3-ultra-550b-a55b` / approved NVIDIA free endpoint | published 550B / 55B | Catalog present, tool call 1/1, stream 7 chunks; preflight tool 0.743 s, stream 0.726 s | model card up to 1M, native NIM profile 256k; free endpoint loaded/safe limits unknown |

Sources: [OpenAI GPT-OSS](https://openai.com/index/introducing-gpt-oss/), [NVIDIA model card](https://build.nvidia.com/nvidia/nemotron-3-ultra-550b-a55b/modelcard), [NVIDIA NIM guide](https://docs.nvidia.com/nim/large-language-models/2.0.6/day-0/get-started-nemotron-3-ultra.html). Endpoint claims come from `.tmp/wave18-hotfix2/stage-02/model-preflight.json`. Credential was read from the existing encrypted user preference in read-only mode, used only for the approved free endpoint, and never placed in the reports.

## Matched Engine/tool tasks

Each task used autonomous `tool_choice: auto`, real Engine/Sidecar, real tool registry/approval/dispatcher, actual isolated file, shell or STDIO MCP endpoint, and a fresh synthetic marker. **Matched comparison has 55 actual attempts per available model**; L's five additional Delegate attempts belong to lifecycle verification and are marked `lifecycle_extra` in the CSV. L and F used the same Native/MCP/Mixed prompts from `scripts/validate_wave17.py`; the Stage 02 copy changed only target selection, credential handling, and the new Shell mode. Shell used the same synthetic command and acceptance on both providers. The source diff and harness are in `.tmp/wave18-hotfix2/stage-02/validate_live_matched.py`.

| Scenario | L completed / run | L first clean / recovered | L mean / median s | F completed / run | F first clean / recovered | F mean / median s | C actual runs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | 10/10 | 9 / 1 | 8.809 / 8.413 | 10/10 | 10 / 0 | 35.959 / 33.248 | 0 blocked |
| MCP | 10/10 | 10 / 0 | 10.064 / 10.009 | **2/10** | 2 / 0 | 23.062 / 19.005 | 0 blocked |
| Mixed | 10/10 | 9 / 1 | 12.973 / 12.507 | 10/10 | 10 / 0 | 25.247 / 23.645 | 0 blocked |
| Shell | 10/10 | 5 / 5 | 9.263 / 8.601 | 10/10 | 10 / 0 | 15.475 / 14.088 | 0 blocked |

F MCP invoked and obtained the correct fresh Host marker in all 10 attempts, but eight answers added Markdown bold or explanatory text instead of the required exact code. The strict completion check correctly counted those eight as FAIL. This is an observed model-output deviation; `MODEL_LIMITATION` is **not** certified because the inherited six conditions are not all established for that exact task. L Shell recovered within five successful attempts after rejected tool calls, including a seven-failure `cwd` sequence in attempt 2. No duplicate side effect was established. Detailed attribution is in `stage-02-defect-attribution.md`.

## Todo / Clarify / Delegate live GUI tasks

These used the actual L or F model through native GUI, Engine/Sidecar and persisted isolated DB state. The copied historical prompts kept `tool_choice: auto`; only output paths, singleton observation, Todo's proof-scope check and F's approved-free Provider setup in the isolated DB were adjusted. GUI process startup, task, DB check, shutdown and fresh singleton probe are included in latency, so their latencies are **not directly comparable** with Engine-only rows above.

| Scenario | L completed / run | L first clean / recovered | L mean / median s | F completed / run | F first clean / recovered | F mean / median s | C runs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Todo | 5/5 | 5 / 0 | 129.954 / 130.738 | **1/5**, 3 PARTIAL, 1 FAIL | 1 / 0 | 72.790 / 73.703 | 0 blocked |
| Clarify | 5/5 | 5 / 0 | 93.232 / 95.707 | 5/5 | 4 / 1 | 57.996 / 59.722 | 0 blocked |
| Delegate | 5/5 | 3 / 2 | 110.094 / 107.668 | 5/5 | 5 / 0 | 77.225 / 72.465 | 0 blocked |

L Delegate attempts 4 and 5 in the matched set, plus 9 and 10 in the five extra lifecycle runs, first sent `max_children` below its schema minimum on spawn, were safely rejected as `invalid_arguments`, and recovered in the same attempt. Aggregate then succeeded with real Child result in all 10; the full lifecycle cohort is 10/10 (6 first clean, 4 recovered; mean/median 109.694/109.059 s). F Delegate completed 5/5. The old aggregate-specific failure did not recur; its original cause remains unresolved. F Todo made an evidenced completed item in **all five** attempts, but in four it performed `get_state` and `complete` during the first turn despite the request to report `in_progress` first. Only one obeyed the exact staged task; three were explicitly PARTIAL and the first remains FAIL under the original, inaccurate harness diagnostic. Host/DB evidence for that first failure also shows early completion, so it is a mixed model step-order and harness-diagnostic case. The first local Clarify harness run exited before model execution in five invocations due to a copied script indentation error. Those five are preserved separately in `.tmp/wave18-hotfix2/stage-02/gui/clarify/` and excluded from model denominators; corrected run is `clarify-repaired/`. Two further Cloud GUI preparation errors also occurred before a model call and are preserved separately.

## Measurement limits and decision

- Per-attempt `token_usage` is the sum of the Agent's logged API `in` and `out` values; `context_usage` is the maximum logged prompt count and observed loaded context when available. Missing data is blank, never inferred. F's free endpoint loaded limit is not exposed. L's 64k config did not make its observed loaded window exceed 4,096.
- Identical user tasks do not imply identical tokenization, system/tool-schema size or loaded context. For example, recorded Native maximum prompt counts differ substantially (L up to 1,993; F up to 8,263). These observations do **not** justify a model ranking by completion rate or speed.
- Cloud C has 0 attempts in every scenario. F completed the requested five Todo, five Clarify and five Delegate GUI attempts on the approved free endpoint. Do not substitute other models or count forced tool choice as success.
- Host Evidence and final answer are separate: F MCP's Host action succeeded 10/10 while its exact task completion was 2/10. L Skill's separate live probes exposed a real Host Evidence false negative, then demonstrated a grounded `TurnFinished` after the minimal fix; see the Memory/Skill report.

Commands and raw evidence: `.tmp/wave18-hotfix2/stage-02/{model-preflight.json,L-*.log,F-*.log,live/,gui/}`. No release, migration, paid call, commit, push, user-profile process termination or user data reset occurred. Next stage must preserve these denominators and fill the remaining real-context, Cloud GUI and interruption gaps before certification.
