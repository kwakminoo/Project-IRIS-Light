# Wave 1.8 Hotfix 3 — Phase 03 UI & Benchmark Readiness

Date: 2026-12-01 KST. Phase 01 model/runtime and Phase 02 active-chat context are the baseline. No formal benchmark adapter, dataset runner, evaluator, or score was added.

## UI: before and after

| Before | After |
| --- | --- |
| The 18 px context ring sat beside the model picker; clicking opened the model list. Its tooltip showed an estimated used/window pair and sometimes an advertised limit. | The same ring stays in the same row and size. Left click still opens the model list. Hover shows a readable breakdown; right click opens a small context/reasoning menu. |
| The gauge estimated the current request but did not show per-chat compaction state or input budget. | It reads the visible chat's active context row after switching, compaction, and reset. It separates whole-window occupancy from the pre-schema input-budget estimate and never uses cumulative API usage. |
| Manual compact/reset backend methods had no UI control. | Right-click menu has per-chat automatic compaction, manual Compact, and confirmed Context Reset. Reset preserves transcript and execution history. |

The hover shows selected model and reasoning request; advertised, requested and observed context; IRIS effective window; estimated current input, generation reserve, pre-schema extra-input upper bound, summary and conversation estimates; automatic-compaction state and count. The dynamically selected Core tool schemas, Core protocol text, and Memory/Wiki retrieval tokens are explicitly **unavailable** there. If `/api/ps` has not reported an allocation, the conservative effective window is marked estimated. The provider's actual acceptance of a reasoning level is not inferred from the selection; the tooltip says that only the request level is known.

## Settings and request path

- GPT-OSS local model defaults to Medium. Low, Medium and High are stored per model in the existing preferences DB. Unsupported models have disabled effort options.
- The chosen level is frozen on each turn, sent through the worker and `StatelessTurn` to the Sidecar, and written as `reasoning_effort` on the actual `/v1/chat/completions` request. The direct Ollama `/api/chat` path sends the selected `think` level. A failover to another GPT-OSS model uses that model's Medium default instead of carrying the previous model's choice.
- Automatic compaction is stored per chat. Turning it off blocks both Phase 02 persistent compaction and Sidecar selective history/result pruning for the next turn. The provider budget gate still rejects overflow. Manual Compact remains available. Reset clears only active context and resets that chat's compaction count.
- A real installed-home smoke turn initially overflowed at 4,096 because the user's long SOUL identity consumed the small prompt window. For windows up to 8,192, the Sidecar now keeps a bounded opening and ending of that identity, inserts an explicit shortening marker, and logs `SOUL_TRUNCATED`. Larger loaded windows retain the full identity. This has a known ceiling: middle SOUL sections are omitted on small runners.

## Benchmark profile and isolation

`iris.runtime.benchmark_profile` captures a JSON profile for both raw Ollama and IRIS comparisons. The CLI is `python -m iris.runtime.benchmark_profile capture PATH` and `... verify PATH`; it requires a loaded model so `/api/ps` can prove the allocation. The captured fields include tag/digest, Ollama version, quantization, advertised and allocated context, generated-token cap, High reasoning, temperature/seed support and values, KV cache, concurrency, model/tool call budgets, wall-time budget, compression policy, and an IRIS commit plus dirty-diff hash. Provider-reported facts and operator-declared settings have separate source/status fields. Missing metadata or a changed allocation fails; `verify` requires fresh operator input for daemon-only settings. The [observed profile](benchmark-profile-observed.json) is **incomplete**: this PC reported Ollama 0.40.15, GPT-OSS 20B MXFP4, and 4,096 allocated tokens, while KV cache, concurrent inference, and temperature/seed support have not been verified.

`isolated_turn` prepares exactly one question with a fresh session ID, no prior transcript, no execution context, no Memory/Wiki/History/learning tool grants, and no external MCP bindings. The Sidecar suppresses user SOUL/context-file and memory loading, disables trajectory saving, and refuses a changed allocated context or excess model calls at the provider boundary. Benchmark compression is fixed off. The existing execution history accepts `source=benchmark` even when normal optional recording is off, stores metrics in SQLite with `training_eligible=false`, and does not render benchmark questions or answers into Wiki. Token metrics remain null when the provider has not supplied them; raw reasoning text is withheld from execution events.

These are preparation contracts, not a runnable official benchmark. Wave 1.9 must attach a separate raw-Ollama/IRIS adapter, enforce wall-time and tool budgets around each item, recheck operator-only daemon settings, and use a fresh engine/session per problem. The observed JSON profile is not benchmark-ready. No BFCL V4, Tau2-Bench, IFEval, or SWE-Bench Verified data or scores were produced.

## Verification

- Ten new focused checks cover per-chat auto-compaction/count/reset, gauge refresh across chat switch and compaction, requested reasoning on the Sidecar wire, profile drift and provider call cap, isolated benchmark wire payload, SQLite-only benchmark metrics, bounded user identity, and user-home context suppression.
- Relevant context, GUI, runtime, and execution-history suites: **71 passed**. The full scripted provider suite passed again after the final isolation fix: **21 passed**. `git diff --check` and compilation passed.
- Real local GPT-OSS 20B Sidecar smoke turns at Low and High both returned `READY`; after the identity fix, High also returned `READY` with the currently installed user Core home. A separate native `/api/chat` High smoke request ended with `stop` and provider-reported 70 input / 42 generated tokens. `/api/ps` reported a 4,096-token allocation. These were short turns, not benchmark workloads.

## Phase 04 integration checks

1. In the running UI, switch between two chats while another turn is active; verify that the ring, tooltip, compaction count, and reset confirmation reflect the visible chat.
2. Toggle automatic compaction, perform manual Compact and Context Reset, then inspect the next actual request and preserved transcript.
3. Inspect Low/Medium/High requests at the provider boundary, including failover and the direct `/api/chat` path; verify what Ollama actually honors.
4. Verify a complete profile against Ollama daemon KV cache, temperature/seed, concurrency, model digest, and a stable loaded context; repeat after model reload and reject drift.
5. In the future adapter, run two synthetic independent problems and check that no first-problem answer, History, Memory, Wiki, learning event, or external tool reaches the second prompt; enforce time, call, and tool limits and check the SQLite metrics against provider returns.
6. Test a near-limit prompt, actual tool schema/result path, GPU stability, and context allocation under the intended High profile. Review whether the bounded SOUL opening/ending retains the instructions needed for ordinary chat; load a larger context when full identity is required. Formal benchmark scores remain Wave 1.9 work.
