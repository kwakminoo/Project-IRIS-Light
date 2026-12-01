# Wave 1.8 Hotfix 3 — Phase 04 Final Integration Gate

Date: 2026-12-01 KST. **Verdict: BLOCKED for a trustworthy formal Wave 1.9 benchmark.** Wave 1.9 benchmark execution and scoring were not started. This verdict covers the current dirty working tree and the observed local Ollama runner, not a clean release build.

## 1. Implemented baseline and architecture

Phase 01 made `/api/ps` allocated context authoritative, bounded the Sidecar request and output, propagated GPT-OSS reasoning effort to `/v1/chat/completions`, and marked unknown GUI allocation honestly. Phase 02 separated per-chat active context (`chat_context_state`) from the original `chat_messages` and added bounded extractive compaction, context-only reset, and query-driven History references. Phase 03 connected the existing context ring to the selected chat, added per-model reasoning and per-chat compact/reset controls, and introduced an isolated benchmark profile contract and SQLite-only benchmark metrics.

Relevant paths: `iris/infrastructure/ollama_client.py`, `iris/context_budget.py`, `iris/engine/{runtime.py,_sidecar_main.py,types.py}`, `iris/runtime/{chat_context.py,past_chats.py,benchmark_profile.py}`, `iris/storage/{conversations.py,execution_history.py}`, `iris/ui/{window/main_window.py,chat/chat_panel.py,widgets/context_ring.py,workers/iris_agent_workers.py,workers/ollama_workers.py,control_actions/chat.py}`. Phase 04 changed only the observed benchmark JSON profile and this report/Wiki record; no production code change was justified by the completed checks. The existing Phase 01–03 dirty source was preserved.

## 2. Observed runtime and hardware

| Fact | Phase 04 evidence |
| --- | --- |
| Model / version | `gpt-oss:20b`, digest `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe`, GGUF MXFP4, Ollama 0.40.15 |
| Maximum / actual / IRIS effective | `/api/show` 131,072; `/api/ps` 4,096; Sidecar `CONTEXT_BUDGET ... budget=4096` |
| Output / input budget | High request `max_tokens=1024`; separate 128-token safety margin; 2,944-token pre-schema input upper bound. Dynamic tool schemas reduce the actual input allowance. `/v1` request has no `num_ctx` override. |
| GPU / CPU | NVIDIA GeForce RTX 5070 Ti, 16,303 MiB total, 14,723–15,851 MiB used during observations, peak observed utilization 85%. `ollama ps` reported 100% GPU; daemon log reported 25/25 layers offloaded. CPU had 8 runner threads; no CPU model-layer split was observed. |
| KV / parallel | Ollama daemon load log: K and V `f16`, 5/5 sequences, `n_ctx_seq=4096`, five slots. User environment also declared `OLLAMA_NUM_PARALLEL=5`. |
| Speed / errors | Live native task 30.66 s wall time; measured generation about 151–155 tokens/s on its last three calls. No CUDA/OOM or prompt truncation was seen in these calls; this does not certify larger contexts. |

The model stayed loaded at 4,096. No maximum-context sweep or GPU-setting change was made.

## 3. T01–T07 gate

| ID | Result | Evidence and limit |
| --- | --- | --- |
| T01 Runtime Configuration | **PASS for observed runner** | One live IRIS High wire capture: `reasoning_effort=high`, `max_tokens=1024`, no `extra_body.num_ctx`, `CONTEXT_BUDGET ... loaded_before_snapshot=4096 ... budget=4096`, response prompt 463 / completion 237, `status=ok`, allocation 4,096. Correct `READY`; provider acceptance beyond this one case is not inferred. |
| T02 Native Agent Execution | **PARTIAL; not a pass** | One isolated High user task read `alpha.txt=17` and `beta.txt=25` via two actual `local.read_file` host actions and returned `42` with both filenames. Native routing, tool results, follow-up reasoning, and final `finish_reason=stop` were observed. Five Provider calls consumed full prompt sizes 650, 685, 719, 1,874, 2,143 and generated 1,024, 1,024, 991, 105, 193 tokens respectively (Ollama daemon log). The first two exactly met the 1,024 cap; per-call finish reasons were not retained, so repeated output limiting cannot be ruled out. The final answer was grounded, not a false completion. Private reasoning exclusion on a subsequent user turn was covered by the scripted Provider regression, not repeated live. |
| T03 Context Lifecycle | **PASS deterministic; live concurrency unverified** | Phase 02 checks prove chat B independence, chat A restoration after switch/reopen, reset of active context, and original transcript preservation. The running UI was not switched during an active live turn. |
| T04 Context Compaction | **PARTIAL** | Deterministic checks prove threshold-triggered compaction, smaller active payload, retained newest exchange, source IDs, original transcript, failed-estimator rollback, direct overflow stop, and per-chat gauge refresh. The implementation uses a short **extractive** summary. There is no LLM summarization path to run once; older exact goals, constraints, execution state, or approvals are not guaranteed to survive in the active summary. The reference explicitly denies new approval and points to original History. No 128K fill was attempted. |
| T05 Cross-Chat Retrieval | **PARTIAL** | Existing Memory, History, and Wiki checks passed; History retrieval checks cover current-chat exclusion, source attribution, relevance filtering, and no fabricated hit on unavailable semantic search. No embedding model inference was used under the GPT-OSS-only policy; a fresh GPT-OSS search-and-answer turn joining all three stores was not observed. |
| T06 UI Synchronization | **PASS test system; live concurrent UI unverified** | Phase 03 tests cover selected-chat gauge, compaction count/reset, effort wire selection, and tooltip limits. Direct offscreen Qt ring check confirmed 18 px widget, ratio 0.171, and High/4,096/1,024/compaction details. No running-app hover/right-click switch during a live turn was observed. |
| T07 Benchmark Readiness | **BLOCKED for formal use** | Fresh observed profile now matches tag/digest/version/MXFP4, allocation 4,096, KV `f16`, five slots, and temperature 0 accepted by raw `/v1` (daemon sampler log showed `temp=0.000`). Raw High 64-token probe returned `finish_reason=length`, so it is not a score. Seed behavior remains unverified; `assert_profile_ready` correctly raises `temperature/seed support is unverified`. Full sampling policy parity (including top-p/top-k), a raw/IRIS adapter, wall-time enforcement, and fresh-session per-item execution remain Wave 1.9 work. The deterministic `isolated_turn` contract excludes prior chat, Memory/Wiki/History/learning grants, SOUL, external MCP, and training eligibility; it grants zero tools, so tool benchmarks need a separate isolated grant design. There was no formal two-item runner trial. |

## 4. Tests, model calls, and issue classification

- Focused existing integration suites: **75 passed** (`phase02`, `phase03`, context GUI/handoff, scripted Provider); related context/retrieval suites: **88 passed**; Memory/execution-history checks: **11 passed**. A final 16-case Phase 02/03 focused rerun passed. Compilation, `git diff --check`, direct Qt ring check, and fresh profile observation check passed. No whole-repository suite or formal benchmark was run.
- Phase 04 actual inference: **two IRIS High user turns / six Provider requests**, plus **one raw GPT-OSS High request** for temperature acceptance (seven requests total). No Qwen, Gemma, cloud, or embedding inference. The first IRIS turn was the native two-file task; the second was the wire-captured `READY` turn. The raw request used `temperature=0`, `seed=123`, `max_tokens=64` and stopped at `length` with 73 input / 64 output tokens; seed efficacy was not established.
- **TEST:** The native probe's process exited 1 after its successful `TurnFinished` because its temporary SQLite database remained open during Windows cleanup. The probe code now closes the DB and compiles; the same model task was not rerun. This did not affect IRIS's tool result or final answer.
- **TEST cleanup:** Automatic approval review rejected both recursive directory deletion and a narrower single-file deletion outside the workspace as `blocked by policy`. The harmless probe database remains at `%TEMP%/iris-hf3-p04-1i2hgcyi/probe.db`; no cleanup workaround was attempted.
- **CONTEXT / MODEL unresolved:** Two native High calls reached the generation cap before the eventual correct completion. The available daemon evidence cannot separate verbose model reasoning from an unsuitable 4,096/1,024 budget or establish each call's finish reason. Treat T02 as partial, and capture per-call finish reasons before certifying tool benchmarks. No SYSTEM protocol failure was reproduced.
- **SYSTEM design ceiling:** Extractive context summary has no actual LLM summarizer and can omit old exact task constraints or approval state. History remains intact, but T04's stronger carryover contract is not certified.
- **PROVIDER / benchmark evidence:** Seed application and complete raw/IRIS sampling parity remain unverified. The profile gate blocks formal evaluation as designed.

## 5. Remaining work and decision

**BLOCKED** means Hotfix 3's full completion criteria are not met and Wave 1.9 **formal benchmark runs must not begin**. A bounded follow-up should (1) retain per-call finish reasons and resolve the two High cap hits at the current allocation, (2) prove current goal/constraints and execution/approval carryover across compaction or narrow the product claim, (3) verify seed and all sampler settings in the same raw/IRIS profile, and (4) exercise the isolated two-item runner and live UI chat-switch state before the final gate is reconsidered. These are evidence/implementation tasks, not an instruction to launch Wave 1.9 now.

No official BFCL, Tau2-Bench, IFEval, or SWE-Bench Verified score was produced.
